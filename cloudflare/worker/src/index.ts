export interface Env {
  DB: D1Database;
  ADMIN_TOKEN: string;
  FCM_SERVICE_ACCOUNT_JSON?: string;
  FIREBASE_PROJECT_NUMBER?: string;
  FIREBASE_APP_ID?: string;
  APP_CHECK_ENFORCED?: string;
}

const json = (value: unknown, status = 200, headers: HeadersInit = {}) =>
  new Response(JSON.stringify(value), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...headers },
  });

const corsHeaders = {
  "access-control-allow-origin": "*",
  "access-control-allow-methods": "GET, POST, OPTIONS",
  "access-control-allow-headers": "content-type, authorization, if-none-match, x-firebase-appcheck",
  "access-control-max-age": "86400",
};

function withCors(response: Response): Response {
  const headers = new Headers(response.headers);
  for (const [key, value] of Object.entries(corsHeaders)) headers.set(key, value);
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
}

async function currentVersion(db: D1Database): Promise<{ version: string; updatedAt: string }> {
  const rows = await db.prepare("SELECT key, value FROM app_meta WHERE key IN ('active_version','updated_at')").all<{key:string;value:string}>();
  const values = Object.fromEntries(rows.results.map((row) => [row.key, row.value]));
  return { version: values.active_version || "bundled", updatedAt: values.updated_at || "" };
}

async function bootstrap(request: Request, env: Env): Promise<Response> {
  const cacheKey = new Request(new URL("/api/v1/bootstrap", request.url).toString());
  const cached = await caches.default.match(cacheKey);
  if (cached) {
    try {
      const cachedCopy = await cached.clone().json() as any;
      const valid = Array.isArray(cachedCopy.categories) && cachedCopy.categories.length > 0 &&
        Array.isArray(cachedCopy.statuses) && cachedCopy.statuses.length > 0;
      if (valid) {
        const cachedEtag = cached.headers.get("etag") || "";
        if (request.headers.get("if-none-match") === cachedEtag) return new Response(null, { status: 304, headers: { etag: cachedEtag, "cache-control": "public, max-age=60" } });
        return cached;
      }
    } catch {}
    await caches.default.delete(cacheKey);
  }
  const meta = await currentVersion(env.DB);
  const uiRow = await env.DB.prepare("SELECT value FROM app_meta WHERE key='ui_config'").first<{value:string}>();
  const uiUpdated = await env.DB.prepare("SELECT value FROM app_meta WHERE key='ui_config_updated_at'").first<{value:string}>();
  const uiConfig = safeUiConfig(uiRow?.value);
  const etag = '"' + meta.version + "-" + (uiUpdated?.value || "0") + '"';
  const result = await env.DB.prepare("SELECT kind, payload_json FROM content_items WHERE version = ? ORDER BY kind, sort_order, item_id")
    .bind(meta.version).all<{kind:string;payload_json:string}>();
  const grouped: Record<string, string[]> = { categories: [], statuses: [], photoStatuses: [] };
  for (const row of result.results) { const target = grouped[row.kind]; if (target) target.push(row.payload_json); }
  // Never publish an empty remote snapshot: native clients will fall back to bundled content on 503.
  if (grouped.categories.length === 0 || grouped.statuses.length === 0) {
    return json({ error: "remote_content_unavailable", version: meta.version,
      categories: grouped.categories.length, statuses: grouped.statuses.length }, 503, { "cache-control": "no-store" });
  }
  const body = '{"app":"STORYK","brand":"استوريك","version":' + JSON.stringify(meta.version) +
    ',"updatedAt":' + JSON.stringify(meta.updatedAt) + ',"language":"ar"' +
    ',"categories":[' + grouped.categories.join(",") + ']' +
    ',"statuses":[' + grouped.statuses.join(",") + ']' +
    ',"photoStatuses":[' + grouped.photoStatuses.join(",") + '],"uiConfig":' + JSON.stringify(uiConfig) + '}';
  const response = new Response(body, { status: 200, headers: { "content-type": "application/json; charset=utf-8", etag, "cache-control": "public, max-age=60" } });
  await caches.default.put(cacheKey, response.clone());
  if (request.headers.get("if-none-match") === etag) return new Response(null, { status: 304, headers: { etag, "cache-control": "public, max-age=60" } });
  return response;
}

async function authorized(request: Request, env: Env): Promise<boolean> {
  const supplied = request.headers.get("authorization") || "";
  if (!env.ADMIN_TOKEN || supplied.length > 4096) return false;
  const expected = `Bearer ${env.ADMIN_TOKEN}`;
  const enc = new TextEncoder();
  const [a, b] = await Promise.all([
    crypto.subtle.digest("SHA-256", enc.encode(supplied)),
    crypto.subtle.digest("SHA-256", enc.encode(expected)),
  ]);
  const x = new Uint8Array(a), y = new Uint8Array(b);
  let diff = 0;
  for (let i = 0; i < x.length; i++) diff |= x[i] ^ y[i];
  const valid = diff === 0;
  // Throttle failed admin-token guesses without limiting legitimate bulk imports.
  if (!valid) {
    try {
      if (await rateLimited(request, env, "admin-auth-fail", 10)) return false;
    } catch {
      // Authentication still fails closed if the limiter's storage is unavailable.
      return false;
    }
  }
  return valid;
}

async function readJson(request: Request, maxBytes = 512 * 1024): Promise<any | null> {
  const contentLength = request.headers.get("content-length");
  if (contentLength !== null && (!/^\d+$/.test(contentLength) || Number(contentLength) > maxBytes)) return null;
  if (!request.body) return null;
  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > maxBytes) {
        await reader.cancel();
        return null;
      }
      chunks.push(value);
    }
    const bytes = new Uint8Array(total);
    let offset = 0;
    for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.byteLength; }
    return JSON.parse(new TextDecoder("utf-8", { fatal: true, ignoreBOM: false }).decode(bytes));
  } catch {
    try { await reader.cancel(); } catch {}
    return null;
  }
}

// D1-backed fixed-window throttling: survives Worker isolate restarts.
// Cloudflare supplies CF-Connecting-IP; clients cannot set this header themselves.
async function rateLimited(request: Request, env: Env, route: string, limit: number): Promise<boolean> {
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(ip));
  const ipKey = Array.from(new Uint8Array(digest)).map((b) => b.toString(16).padStart(2, "0")).join("");
  const now = Math.floor(Date.now() / 60000);
  const key = route + ":" + ipKey;
  const row = await env.DB.prepare(
    "INSERT INTO api_rate_limits(bucket_key, window_start, hits) VALUES(?,?,1) " +
    "ON CONFLICT(bucket_key) DO UPDATE SET " +
    "hits=CASE WHEN api_rate_limits.window_start=excluded.window_start THEN api_rate_limits.hits+1 ELSE 1 END, " +
    "window_start=excluded.window_start RETURNING hits"
  ).bind(key, now).first<{hits:number}>();
  return Number(row?.hits || 0) > limit;
}

function rateLimitResponse(): Response {
  return json({ error: "rate_limited", retryAfterSeconds: 60 }, 429, { "retry-after": "60" });
}
type AppCheckJwk = JsonWebKey & { kid?: string; alg?: string; use?: string };
let appCheckJwksCache: { keys: AppCheckJwk[]; expiresAt: number } | null = null;

function base64UrlBytes(value: string): Uint8Array {
  if (!/^[A-Za-z0-9_-]+$/.test(value)) throw new Error("invalid_base64url");
  const normalized = value.replace(/-/g, "+").replace(/_/g, "/");
  const binary = atob(normalized + "=".repeat((4 - normalized.length % 4) % 4));
  return Uint8Array.from(binary, (character) => character.charCodeAt(0));
}

async function appCheckJwks(forceRefresh = false): Promise<AppCheckJwk[]> {
  if (!forceRefresh && appCheckJwksCache && appCheckJwksCache.expiresAt > Date.now()) {
    return appCheckJwksCache.keys;
  }
  const response = await fetch("https://firebaseappcheck.googleapis.com/v1/jwks", {
    headers: { accept: "application/json" },
    signal: AbortSignal.timeout(5000),
  });
  if (!response.ok) throw new Error("app_check_jwks_unavailable");
  const data = await response.json() as { keys?: AppCheckJwk[] };
  if (!Array.isArray(data.keys) || data.keys.length === 0) throw new Error("app_check_jwks_invalid");
  const cacheControl = response.headers.get("cache-control") || "";
  const maxAge = Number(cacheControl.match(/max-age=(\d+)/i)?.[1] || 21600);
  const ttlSeconds = Math.min(Math.max(Number.isFinite(maxAge) ? maxAge : 21600, 300), 21600);
  appCheckJwksCache = { keys: data.keys, expiresAt: Date.now() + ttlSeconds * 1000 };
  return data.keys;
}

async function verifyAppCheckToken(token: string, env: Env): Promise<boolean> {
  try {
    const projectNumber = env.FIREBASE_PROJECT_NUMBER || "";
    const appId = env.FIREBASE_APP_ID || "";
    if (!projectNumber || !appId || token.length > 8192) return false;
    const parts = token.split(".");
    if (parts.length !== 3) return false;
    const header = JSON.parse(new TextDecoder().decode(base64UrlBytes(parts[0]))) as Record<string, unknown>;
    const claims = JSON.parse(new TextDecoder().decode(base64UrlBytes(parts[1]))) as Record<string, unknown>;
    if (header.alg !== "RS256" || header.typ !== "JWT" || typeof header.kid !== "string") return false;
    const now = Math.floor(Date.now() / 1000);
    const audiences = Array.isArray(claims.aud) ? claims.aud : [claims.aud];
    if (claims.iss !== `https://firebaseappcheck.googleapis.com/${projectNumber}` ||
        !audiences.includes(`projects/${projectNumber}`) ||
        claims.sub !== appId ||
        typeof claims.exp !== "number" || !Number.isFinite(claims.exp) || claims.exp <= now ||
        typeof claims.iat !== "number" || !Number.isFinite(claims.iat) || claims.iat > now + 60 ||
        claims.iat < now - 2 * 60 * 60 || claims.exp <= claims.iat || claims.exp - claims.iat > 60 * 60) {
      return false;
    }
    let keys = await appCheckJwks();
    let jwk = keys.find((key) => key.kid === header.kid && key.kty === "RSA" && (!key.alg || key.alg === "RS256") && (!key.use || key.use === "sig"));
    if (!jwk) {
      keys = await appCheckJwks(true);
      jwk = keys.find((key) => key.kid === header.kid && key.kty === "RSA" && (!key.alg || key.alg === "RS256") && (!key.use || key.use === "sig"));
    }
    if (!jwk) return false;
    const publicKey = await crypto.subtle.importKey(
      "jwk", jwk, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]
    );
    return await crypto.subtle.verify(
      "RSASSA-PKCS1-v1_5", publicKey, base64UrlBytes(parts[2]),
      new TextEncoder().encode(parts[0] + "." + parts[1])
    );
  } catch {
    return false;
  }
}

// During rollout, old installed versions may omit the attestation header.
// Once the new APK is distributed, set APP_CHECK_ENFORCED=true to reject them.
async function appCheckAllowed(request: Request, env: Env): Promise<boolean> {
  const token = request.headers.get("X-Firebase-AppCheck");
  if (!token) return env.APP_CHECK_ENFORCED !== "true";
  return verifyAppCheckToken(token, env);
}



const DEFAULT_UI_CONFIG = {
  accentColor: "#16A085",
  hiddenCategories: [],
  categoryOrder: [],
  homeTitle: "كل حالة بتحكي حكاية",
  homeSubtitle: "حالات سودانية وعربية تعبّر عنك",
  showDailyFeature: true
};
const ALLOWED_CATEGORY_IDS = new Set(["love","sad","separation","longing","joy","religion","dua","daily","success","sudan","society","wisdom","poetry","morning","pride","faith","mine","ramadan","friday","reproach","fun"]);
function safeUiConfig(raw?: string): Record<string, unknown> {
  try {
    const parsed = raw ? JSON.parse(raw) : {};
    return {
      accentColor: typeof parsed.accentColor === "string" && /^#[0-9A-Fa-f]{6}$/.test(parsed.accentColor) ? parsed.accentColor : DEFAULT_UI_CONFIG.accentColor,
      hiddenCategories: Array.isArray(parsed.hiddenCategories) ? parsed.hiddenCategories.filter((x: unknown) => typeof x === "string" && ALLOWED_CATEGORY_IDS.has(x)).slice(0, 30) : [],
      categoryOrder: Array.isArray(parsed.categoryOrder) ? parsed.categoryOrder.filter((x: unknown) => typeof x === "string" && ALLOWED_CATEGORY_IDS.has(x)).slice(0, 30) : [],
      homeTitle: typeof parsed.homeTitle === "string" ? parsed.homeTitle.slice(0, 60) : DEFAULT_UI_CONFIG.homeTitle,
      homeSubtitle: typeof parsed.homeSubtitle === "string" ? parsed.homeSubtitle.slice(0, 100) : DEFAULT_UI_CONFIG.homeSubtitle,
      showDailyFeature: typeof parsed.showDailyFeature === "boolean" ? parsed.showDailyFeature : true
    };
  } catch { return { ...DEFAULT_UI_CONFIG }; }
}
async function saveUiConfig(request: Request, env: Env): Promise<Response> {
  if (!(await authorized(request, env))) return json({ error: "unauthorized" }, 401);
  const data = await readJson(request);
  if (!data || typeof data !== "object" || Array.isArray(data)) return json({ error: "invalid_ui_config" }, 400);
  const keys = Object.keys(data);
  const allowed = ["accentColor","hiddenCategories","categoryOrder","homeTitle","homeSubtitle","showDailyFeature"];
  if (keys.some(key => !allowed.includes(key))) return json({ error: "unsupported_ui_config_key" }, 400);
  if (data.accentColor !== undefined && (typeof data.accentColor !== "string" || !/^#[0-9A-Fa-f]{6}$/.test(data.accentColor))) return json({ error: "invalid_accent_color" }, 400);
  for (const key of ["hiddenCategories","categoryOrder"]) {
    if (data[key] !== undefined && (!Array.isArray(data[key]) || data[key].length > 30 || data[key].some((x: unknown) => typeof x !== "string" || !ALLOWED_CATEGORY_IDS.has(x)))) return json({ error: "invalid_" + key }, 400);
  }
  if (data.homeTitle !== undefined && (typeof data.homeTitle !== "string" || data.homeTitle.length > 60)) return json({ error: "invalid_home_title" }, 400);
  if (data.homeSubtitle !== undefined && (typeof data.homeSubtitle !== "string" || data.homeSubtitle.length > 100)) return json({ error: "invalid_home_subtitle" }, 400);
  if (data.showDailyFeature !== undefined && typeof data.showDailyFeature !== "boolean") return json({ error: "invalid_show_daily_feature" }, 400);
  const merged = { ...DEFAULT_UI_CONFIG, ...safeUiConfig(JSON.stringify(data)) };
  const updatedAt = new Date().toISOString();
  await env.DB.batch([
    env.DB.prepare("INSERT OR REPLACE INTO app_meta(key,value) VALUES ('ui_config',?)").bind(JSON.stringify(merged)),
    env.DB.prepare("INSERT OR REPLACE INTO app_meta(key,value) VALUES ('ui_config_updated_at',?)").bind(updatedAt)
  ]);
  await caches.default.delete(new Request(new URL("/api/v1/bootstrap", request.url).toString()));
  return json({ ok: true, uiConfig: merged, updatedAt });
}

async function startImport(request: Request, env: Env): Promise<Response> {
  if (!(await authorized(request, env))) return json({ error: "unauthorized" }, 401);
  const data = await readJson(request, 8 * 1024);
  const version = data?.version;
  const counts = data?.counts;
  if (typeof version !== "string" || !/^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/.test(version) ||
      !counts || typeof counts !== "object" || Array.isArray(counts)) {
    return json({ error: "invalid_import_manifest" }, 400);
  }
  const limits: Record<string, number> = { categories: 100, statuses: 50000, photoStatuses: 10000 };
  for (const key of Object.keys(limits)) {
    if (!Number.isSafeInteger(counts[key]) || counts[key] < (key === "categories" || key === "statuses" ? 1 : 0) ||
        counts[key] > limits[key]) return json({ error: "invalid_counts" }, 400);
  }
  const total = counts.categories + counts.statuses + counts.photoStatuses;
  if (!Number.isSafeInteger(total) || total > 60000) return json({ error: "invalid_counts" }, 400);
  // Never stage over the active snapshot: startImport deletes rows for its version.
  // Reusing active_version here would erase live content before the replacement is ready.
  const active = await env.DB.prepare("SELECT value FROM app_meta WHERE key='active_version'").first<{value:string}>();
  if (active?.value === version) return json({ error: "version_already_active" }, 409);
  // Serialize imports because all import requests share one staging manifest.
  const lockNow = Date.now();
  const lockToken = crypto.randomUUID();
  const acquired = await env.DB.prepare(
    "INSERT INTO import_locks(lock_id,version,lease_until,lock_token) VALUES(1,?,?,?) " +
    "ON CONFLICT(lock_id) DO UPDATE SET version=excluded.version, lease_until=excluded.lease_until, lock_token=excluded.lock_token " +
    "WHERE import_locks.lease_until < ? RETURNING lock_token"
  ).bind(version, lockNow + 15 * 60 * 1000, lockToken, lockNow).first<{lock_token:string}>();
  if (!acquired) return json({ error: "another_import_in_progress" }, 409);
  const stagingNow = Date.now();
  await env.DB.batch([
    env.DB.prepare("INSERT OR REPLACE INTO app_meta(key,value) SELECT 'staging_version',? WHERE EXISTS (SELECT 1 FROM import_locks WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=?)").bind(version, version, lockToken, stagingNow),
    env.DB.prepare("INSERT OR REPLACE INTO app_meta(key,value) SELECT 'staging_categories',? WHERE EXISTS (SELECT 1 FROM import_locks WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=?)").bind(String(counts.categories), version, lockToken, stagingNow),
    env.DB.prepare("INSERT OR REPLACE INTO app_meta(key,value) SELECT 'staging_statuses',? WHERE EXISTS (SELECT 1 FROM import_locks WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=?)").bind(String(counts.statuses), version, lockToken, stagingNow),
    env.DB.prepare("INSERT OR REPLACE INTO app_meta(key,value) SELECT 'staging_photoStatuses',? WHERE EXISTS (SELECT 1 FROM import_locks WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=?)").bind(String(counts.photoStatuses), version, lockToken, stagingNow),
    env.DB.prepare("DELETE FROM content_items WHERE version = ? AND EXISTS (SELECT 1 FROM import_locks WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=?)").bind(version, version, lockToken, stagingNow),
  ]);
  const stagingOwned = await env.DB.prepare("SELECT 1 FROM import_locks WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=?")
    .bind(version, lockToken, Date.now()).first();
  if (!stagingOwned) return json({ error: "import_lock_expired" }, 409);
  return json({ ok: true, version, lockToken, expected: counts });
}

async function importChunk(request: Request, env: Env): Promise<Response> {
  if (!(await authorized(request, env))) return json({ error: "unauthorized" }, 401);
  const data = await readJson(request);
  const allowed = ["categories", "statuses", "photoStatuses"];
  const version = data?.version;
  const lockToken = typeof data?.lockToken === "string" ? data.lockToken : "";
  if (!lockToken || typeof version !== "string" || !/^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/.test(version) ||
      !allowed.includes(data?.kind) || !Array.isArray(data?.items) ||
      data.items.length < 1 || data.items.length > 100 ||
      !Number.isSafeInteger(data.offset) || data.offset < 0) {
    return json({ error: "invalid_chunk" }, 400);
  }
  const lockNow = Date.now();
  const lock = await env.DB.prepare("SELECT version, lease_until, lock_token FROM import_locks WHERE lock_id=1").first<{version:string;lease_until:number;lock_token:string}>();
  if (!lock || lock.version !== version || lock.lock_token !== lockToken || lock.lease_until < lockNow) return json({ error: "import_lock_expired" }, 409);
  const renewed = await env.DB.prepare("UPDATE import_locks SET lease_until=? WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=? RETURNING version")
    .bind(lockNow + 15 * 60 * 1000, version, lockToken, lockNow).first<{version:string}>();
  if (!renewed) return json({ error: "import_lock_expired" }, 409);
  const staging = await env.DB.prepare("SELECT value FROM app_meta WHERE key='staging_version'").first<{value:string}>();
  if (!staging || staging.value !== version) return json({ error: "staging_version_mismatch" }, 409);
  const expectedRow = await env.DB.prepare("SELECT value FROM app_meta WHERE key=?")
    .bind("staging_" + data.kind).first<{value:string}>();
  const expectedCount = Number(expectedRow?.value);
  if (!Number.isSafeInteger(expectedCount) || data.offset + data.items.length > expectedCount) {
    return json({ error: "chunk_out_of_range" }, 400);
  }
  const statements = [];
  for (let i = 0; i < data.items.length; i++) {
    const item = data.items[i];
    if (!item || typeof item !== "object" || Array.isArray(item) ||
        (typeof item.id !== "string" && typeof item.id !== "number")) {
      return json({ error: `invalid_item_${i}` }, 400);
    }
    const itemId = String(item.id).trim();
    if (!itemId || itemId.length > 100) return json({ error: `invalid_item_id_${i}` }, 400);
    if ((data.kind === "statuses" || data.kind === "photoStatuses") &&
        (!Number.isSafeInteger(item.id) || item.id < 0)) {
      return json({ error: `invalid_status_id_${i}`, expected: "non-negative integer" }, 400);
    }
    // Fence every write in SQL itself: a lease can expire or be acquired by
    // another importer after the renewal query but before this INSERT executes.
    statements.push(env.DB.prepare(
      "INSERT OR REPLACE INTO content_items(version,kind,item_id,sort_order,payload_json) " +
      "SELECT ?,?,?,?,? WHERE EXISTS (SELECT 1 FROM import_locks WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=?)"
    ).bind(version, data.kind, itemId, data.offset + i, JSON.stringify(item), version, lockToken, Date.now()));
  }
  for (let i = 0; i < statements.length; i += 40) await env.DB.batch(statements.slice(i, i + 40));
  const stillOwnsLease = await env.DB.prepare(
    "SELECT 1 AS owned FROM import_locks WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=?"
  ).bind(version, lockToken, Date.now()).first<{owned:number}>();
  if (!stillOwnsLease) return json({ error: "import_lock_expired" }, 409);
  return json({ ok: true, kind: data.kind, received: data.items.length });
}

async function commitImport(request: Request, env: Env): Promise<Response> {
  if (!(await authorized(request, env))) return json({ error: "unauthorized" }, 401);
  const data = await readJson(request);
  const importVersion = String(data?.version || "");
  const lockToken = typeof data?.lockToken === "string" ? data.lockToken : "";
  const lockNow = Date.now();
  const lock = await env.DB.prepare("SELECT version, lease_until, lock_token FROM import_locks WHERE lock_id=1").first<{version:string;lease_until:number;lock_token:string}>();
  if (!importVersion || !lockToken || !lock || lock.version !== importVersion || lock.lock_token !== lockToken || lock.lease_until < lockNow) return json({ error: "import_lock_expired" }, 409);
  const renewed = await env.DB.prepare("UPDATE import_locks SET lease_until=? WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=? RETURNING version")
    .bind(lockNow + 15 * 60 * 1000, importVersion, lockToken, lockNow).first<{version:string}>();
  if (!renewed) return json({ error: "import_lock_expired" }, 409);
  const staging = await env.DB.prepare("SELECT value FROM app_meta WHERE key='staging_version'").first<{value:string}>();
  if (!staging || staging.value !== importVersion) return json({ error: "staging_version_mismatch" }, 409);
  const rows = await env.DB.prepare(
    "SELECT kind, COUNT(*) AS total FROM content_items WHERE version=? GROUP BY kind"
  ).bind(String(data.version)).all<{kind:string;total:number}>();
  const actual = Object.fromEntries(rows.results.map((row) => [row.kind, row.total]));
  const expectedRows = await env.DB.prepare(
    "SELECT key,value FROM app_meta WHERE key IN ('staging_categories','staging_statuses','staging_photoStatuses')"
  ).all<{key:string;value:string}>();
  const expected = Object.fromEntries(expectedRows.results.map((row) => [row.key.replace("staging_", ""), Number(row.value)]));
  for (const kind of ["categories", "statuses", "photoStatuses"]) {
    if ((actual[kind] || 0) !== (expected[kind] || 0)) {
      return json({ error: "content_count_mismatch", kind, expected: expected[kind] || 0, actual: actual[kind] || 0 }, 409);
    }
  }
  const activeRow = await env.DB.prepare("SELECT value FROM app_meta WHERE key='active_version'").first<{value:string}>();
  const previousVersion = activeRow?.value || "";
  let newlyAdded = 0;
  if (previousVersion) {
    const added = await env.DB.prepare(
      "SELECT COUNT(*) AS total FROM content_items staged WHERE staged.version=? AND staged.kind IN ('statuses','photoStatuses') AND NOT EXISTS (SELECT 1 FROM content_items active WHERE active.version=? AND active.kind=staged.kind AND active.item_id=staged.item_id)"
    ).bind(String(data.version), previousVersion).first<{total:number}>();
    newlyAdded = Number(added?.total || 0);
  } else {
    newlyAdded = Number(expected.statuses || 0) + Number(expected.photoStatuses || 0);
  }
  const updatedAt = new Date().toISOString();
  // Publish only while this import still owns the live lease.
  const publishNow = Date.now();
  await env.DB.batch([
    env.DB.prepare("UPDATE app_meta SET value=? WHERE key='active_version' AND EXISTS (SELECT 1 FROM import_locks WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=?)").bind(importVersion, importVersion, lockToken, publishNow),
    env.DB.prepare("UPDATE app_meta SET value=? WHERE key='updated_at' AND EXISTS (SELECT 1 FROM import_locks WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=?)").bind(updatedAt, importVersion, lockToken, publishNow),
    env.DB.prepare("DELETE FROM content_items WHERE version <> ? AND EXISTS (SELECT 1 FROM import_locks WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=?)").bind(importVersion, importVersion, lockToken, publishNow),
    env.DB.prepare("DELETE FROM app_meta WHERE key LIKE 'staging_%' AND EXISTS (SELECT 1 FROM import_locks WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=?)").bind(importVersion, lockToken, publishNow),
    env.DB.prepare("DELETE FROM import_locks WHERE lock_id=1 AND version=? AND lock_token=? AND lease_until>=?").bind(importVersion, lockToken, publishNow),
  ]);
  const published = await env.DB.prepare("SELECT value FROM app_meta WHERE key='active_version'").first<{value:string}>();
  if (published?.value !== importVersion) return json({ error: "import_lock_lost_before_publish" }, 409);
  await caches.default.delete(new Request(new URL("/api/v1/bootstrap", request.url).toString()));
  let notification: Record<string, unknown> = { skipped: true, reason: "no_new_statuses" };
  if (newlyAdded > 0) {
    try {
      const pushRequest = new Request(new URL("/api/v1/admin/notifications/send", request.url), {
        method: "POST",
        headers: { authorization: `Bearer ${env.ADMIN_TOKEN}`, "content-type": "application/json" },
        body: JSON.stringify({
          title: "حالات جديدة في استوريك",
          body: `أُضيفت ${newlyAdded} حالة جديدة. افتح استوريك واكتشف الجديد!`,
          segment: "all",
        }),
      });
      const pushResponse = await sendPush(pushRequest, env, true);
      notification = await pushResponse.json() as Record<string, unknown>;
    } catch {
      notification = { ok: false, error: "notification_send_failed" };
    }
  }
  return json({ ok: true, version: String(data.version), updatedAt, counts: expected, newlyAdded, notification });
}


function b64url(bytes: Uint8Array): string {
  let s = ""; for (const b of bytes) s += String.fromCharCode(b);
  return btoa(s).replace(/=/g, "").replace(/\+/g, "-").replace(/\//g, "_");
}
function pemBytes(pem: string): Uint8Array {
  const raw = atob(pem.replace(/-----BEGIN PRIVATE KEY-----|-----END PRIVATE KEY-----|\s/g, ""));
  return Uint8Array.from(raw, ch => ch.charCodeAt(0));
}
async function fcmToken(sa: any): Promise<string> {
  const now = Math.floor(Date.now()/1000);
  const enc = new TextEncoder();
  const head = b64url(enc.encode(JSON.stringify({alg:"RS256",typ:"JWT"})));
  const claim = b64url(enc.encode(JSON.stringify({iss:sa.client_email,scope:"https://www.googleapis.com/auth/firebase.messaging",aud:sa.token_uri||"https://oauth2.googleapis.com/token",iat:now,exp:now+3600})));
  const unsigned = head+"."+claim;
  const key = await crypto.subtle.importKey("pkcs8",pemBytes(sa.private_key),{name:"RSASSA-PKCS1-v1_5",hash:"SHA-256"},false,["sign"]);
  const sig = new Uint8Array(await crypto.subtle.sign("RSASSA-PKCS1-v1_5",key,enc.encode(unsigned)));
  const assertion = unsigned+"."+b64url(sig);
  const r = await fetch("https://oauth2.googleapis.com/token",{method:"POST",headers:{"content-type":"application/x-www-form-urlencoded"},body:new URLSearchParams({grant_type:"urn:ietf:params:oauth:grant-type:jwt-bearer",assertion}),signal:AbortSignal.timeout(10000)});
  const j:any = await r.json(); if(!r.ok||!j.access_token) throw new Error("fcm_oauth_failed"); return j.access_token;
}
async function deviceRegister(request:Request,env:Env):Promise<Response>{
  if (await rateLimited(request, env, "device-register", 20)) return rateLimitResponse();
  if (!(await appCheckAllowed(request, env))) return json({ error: "app_check_required" }, 401);
  const d=await readJson(request, 8 * 1024);
  const token=typeof d?.token==="string"?d.token.trim():"";
  if(token.length<100||token.length>4096||!/^[\x21-\x7E]+$/.test(token))return json({error:"invalid_token"},400);
  // The app currently supports the global audience only; never let public clients
  // create arbitrary segments that affect administrative notification targeting.
  if (d.segment !== undefined && d.segment !== "all") return json({error:"invalid_segment"},400);
  await env.DB.prepare("INSERT INTO device_tokens(token,segment,updated_at) VALUES(?, 'all', ?) ON CONFLICT(token) DO UPDATE SET segment='all',updated_at=excluded.updated_at").bind(token,new Date().toISOString()).run();
  return json({ok:true});
}
async function deviceUnregister(request:Request,env:Env):Promise<Response>{
  if (await rateLimited(request, env, "device-unregister", 20)) return rateLimitResponse();
  if (!(await appCheckAllowed(request, env))) return json({ error: "app_check_required" }, 401);
  const d=await readJson(request, 8 * 1024);
  const token=typeof d?.token==="string"?d.token.trim():"";
  if(token.length<100||token.length>4096||!/^[\x21-\x7E]+$/.test(token))return json({error:"invalid_token"},400);
  await env.DB.prepare("DELETE FROM device_tokens WHERE token=?").bind(token).run();
  // Same response whether the token existed or not; do not expose registration state.
  return json({ok:true});
}
async function sendPush(request:Request,env:Env,internalImport=false):Promise<Response>{
  if(!(await authorized(request,env)))return json({error:"unauthorized"},401);
  // Bound authenticated notification volume too; a valid admin token must not enable push flooding.
  if(!internalImport && await rateLimited(request, env, "admin-send-push", 5)) return rateLimitResponse();
  if(!env.FCM_SERVICE_ACCOUNT_JSON)return json({error:"fcm_service_account_not_configured"},503);
  const d=await readJson(request, 8 * 1024);
  const title=typeof d?.title==="string"?d.title.trim():"";
  const body=typeof d?.body==="string"?d.body.trim():"";
  const segment=typeof d?.segment==="string"?d.segment:"all";
  if(!title||!body||title.length>90||body.length>900)return json({error:"invalid_title_or_body"},400);
  if(segment!=="all")return json({error:"invalid_segment"},400);
  let sa:any; try{sa=JSON.parse(env.FCM_SERVICE_ACCOUNT_JSON)}catch{return json({error:"invalid_fcm_service_account"},500)}
  if(typeof sa.project_id!=="string"||!/^[a-z0-9][a-z0-9-]{4,62}$/.test(sa.project_id)||
     typeof sa.client_email!=="string"||!sa.client_email.endsWith(".iam.gserviceaccount.com")||
     typeof sa.private_key!=="string"||!sa.private_key.includes("BEGIN PRIVATE KEY")) {
    return json({error:"invalid_fcm_service_account_fields"},500);
  }
  const rows=segment==="all"?await env.DB.prepare("SELECT token FROM device_tokens").all<{token:string}>():await env.DB.prepare("SELECT token FROM device_tokens WHERE segment=?").bind(segment).all<{token:string}>();
  const tokens=rows.results.map(x=>x.token); if(!tokens.length)return json({ok:true,sent:0,failed:0});
  const access=await fcmToken(sa); let sent=0,failed=0; const invalid:string[]=[];
  for(let i=0;i<tokens.length;i+=100){
    await Promise.all(tokens.slice(i,i+100).map(async token=>{
      const r=await fetch("https://fcm.googleapis.com/v1/projects/"+sa.project_id+"/messages:send",{method:"POST",headers:{authorization:"Bearer "+access,"content-type":"application/json"},body:JSON.stringify({message:{token,notification:{title,body},android:{priority:"HIGH",notification:{channel_id:"storyk_messages",sound:"default"}},data:{open:"storyk_home"}}}),signal:AbortSignal.timeout(15000)});
      if(r.ok){sent++;return;} failed++; const e=await r.text(); if(r.status===404||/UNREGISTERED|registration-token-not-registered/.test(e))invalid.push(token);
    }));
  }
  for(let i=0;i<invalid.length;i+=50)await env.DB.batch(invalid.slice(i,i+50).map(t=>env.DB.prepare("DELETE FROM device_tokens WHERE token=?").bind(t)));
  return json({ok:true,sent,failed,removedInvalidTokens:invalid.length,segment});
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    if (request.method === "OPTIONS") return withCors(new Response(null, { status: 204 }));
    const url = new URL(request.url);
    let response: Response;
    try {
      if (request.method === "GET" && url.pathname === "/api/v1/health") {
        const meta = await currentVersion(env.DB);
        response = json({ ok: true, service: "STORYK API", version: meta.version, updatedAt: meta.updatedAt });
      } else if (request.method === "GET" && ["/api/v1/bootstrap", "/api/v1/content"].includes(url.pathname)) {
        response = await bootstrap(request, env);
      } else if (request.method === "POST" && url.pathname === "/api/v1/admin/import/start") {
        response = await startImport(request, env);
      } else if (request.method === "POST" && url.pathname === "/api/v1/admin/import/chunk") {
        response = await importChunk(request, env);
      } else if (request.method === "POST" && url.pathname === "/api/v1/admin/import/commit") {
        response = await commitImport(request, env);
      } else if (request.method === "POST" && url.pathname === "/api/v1/devices/register") {
        response = await deviceRegister(request, env);
      } else if (request.method === "POST" && url.pathname === "/api/v1/devices/unregister") {
        response = await deviceUnregister(request, env);
      } else if (request.method === "POST" && url.pathname === "/api/v1/admin/ui-config") {
        response = await saveUiConfig(request, env);
      } else if (request.method === "POST" && (url.pathname === "/api/v1/admin/notifications/send" || url.pathname === "/api/v1/admin/announcements/send")) {
        response = await sendPush(request, env);
      } else {
        response = json({ error: "not_found" }, 404);
      }
    } catch (error) {
      response = json({ error: "internal_error" }, 500);
    }
    return withCors(response);
  },
  async scheduled(_controller: ScheduledController, env: Env, ctx: ExecutionContext): Promise<void> {
    const cutoff = Math.floor(Date.now() / 60000) - 1440;
    const staleDeviceCutoff = new Date(Date.now() - 120 * 24 * 60 * 60 * 1000).toISOString();
    ctx.waitUntil(Promise.all([
      env.DB.prepare("DELETE FROM api_rate_limits WHERE window_start < ?").bind(cutoff).run(),
      // Remove abandoned FCM registrations so the token table cannot grow forever.
      env.DB.prepare("DELETE FROM device_tokens WHERE updated_at < ?").bind(staleDeviceCutoff).run(),
    ]));
  },
};