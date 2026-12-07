export interface Env {
  DB: D1Database;
  ADMIN_TOKEN: string;
}

const json = (value: unknown, status = 200, headers: HeadersInit = {}) =>
  new Response(JSON.stringify(value), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...headers },
  });

const corsHeaders = {
  "access-control-allow-origin": "*",
  "access-control-allow-methods": "GET, POST, OPTIONS",
  "access-control-allow-headers": "content-type, authorization, if-none-match",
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
    const cachedEtag = cached.headers.get("etag") || "";
    if (request.headers.get("if-none-match") === cachedEtag) {
      return new Response(null, { status: 304, headers: { etag: cachedEtag, "cache-control": "public, max-age=60" } });
    }
    return cached;
  }
  const meta = await currentVersion(env.DB);
  const etag = '"' + meta.version + '"';
  const result = await env.DB.prepare(
    "SELECT kind, payload_json FROM content_items WHERE version = ? ORDER BY kind, sort_order, item_id"
  ).bind(meta.version).all<{kind:string;payload_json:string}>();
  const grouped: Record<string, string[]> = { categories: [], statuses: [], photoStatuses: [] };
  for (const row of result.results) {
    const target = grouped[row.kind];
    if (target) target.push(row.payload_json);
  }
  const body = '{"app":"STORYK","brand":"استوريك","version":' + JSON.stringify(meta.version) +
    ',"updatedAt":' + JSON.stringify(meta.updatedAt) + ',"language":"ar"' +
    ',"categories":[' + grouped.categories.join(",") + ']' +
    ',"statuses":[' + grouped.statuses.join(",") + ']' +
    ',"photoStatuses":[' + grouped.photoStatuses.join(",") + ']}';
  const response = new Response(body, {
    status: 200,
    headers: { "content-type": "application/json; charset=utf-8", etag, "cache-control": "public, max-age=60" },
  });
  await caches.default.put(cacheKey, response.clone());
  if (request.headers.get("if-none-match") === etag) {
    return new Response(null, { status: 304, headers: { etag, "cache-control": "public, max-age=60" } });
  }
  return response;
}

function authorized(request: Request, env: Env): boolean {
  return Boolean(env.ADMIN_TOKEN) && request.headers.get("authorization") === `Bearer ${env.ADMIN_TOKEN}`;
}

async function readJson(request: Request): Promise<any | null> {
  try { return await request.json(); } catch { return null; }
}

async function startImport(request: Request, env: Env): Promise<Response> {
  if (!authorized(request, env)) return json({ error: "unauthorized" }, 401);
  const data = await readJson(request);
  if (!data || !data.version || !data.counts) return json({ error: "invalid_import_manifest" }, 400);
  const counts = data.counts;
  for (const key of ["categories", "statuses", "photoStatuses"]) {
    if (!Number.isInteger(counts[key]) || counts[key] < 0) return json({ error: "invalid_counts" }, 400);
  }
  await env.DB.batch([
    env.DB.prepare("INSERT OR REPLACE INTO app_meta(key,value) VALUES ('staging_version', ?)").bind(String(data.version)),
    env.DB.prepare("INSERT OR REPLACE INTO app_meta(key,value) VALUES ('staging_categories', ?)").bind(String(counts.categories)),
    env.DB.prepare("INSERT OR REPLACE INTO app_meta(key,value) VALUES ('staging_statuses', ?)").bind(String(counts.statuses)),
    env.DB.prepare("INSERT OR REPLACE INTO app_meta(key,value) VALUES ('staging_photoStatuses', ?)").bind(String(counts.photoStatuses)),
    env.DB.prepare("DELETE FROM content_items WHERE version = ?").bind(String(data.version)),
  ]);
  return json({ ok: true, version: String(data.version), expected: counts });
}

async function importChunk(request: Request, env: Env): Promise<Response> {
  if (!authorized(request, env)) return json({ error: "unauthorized" }, 401);
  const data = await readJson(request);
  const allowed = ["categories", "statuses", "photoStatuses"];
  if (!data || !data.version || !allowed.includes(data.kind) || !Array.isArray(data.items) || data.items.length > 100) {
    return json({ error: "invalid_chunk" }, 400);
  }
  const staging = await env.DB.prepare("SELECT value FROM app_meta WHERE key='staging_version'").first<{value:string}>();
  if (!staging || staging.value !== String(data.version)) return json({ error: "staging_version_mismatch" }, 409);
  const statements = [];
  for (let i = 0; i < data.items.length; i++) {
    const item = data.items[i];
    if (!item || item.id === undefined) return json({ error: `invalid_item_${i}` }, 400);
    statements.push(env.DB.prepare(
      "INSERT OR REPLACE INTO content_items(version,kind,item_id,sort_order,payload_json) VALUES(?,?,?,?,?)"
    ).bind(String(data.version), data.kind, String(item.id), Number(data.offset || 0) + i, JSON.stringify(item)));
  }
  for (let i = 0; i < statements.length; i += 40) await env.DB.batch(statements.slice(i, i + 40));
  return json({ ok: true, kind: data.kind, received: data.items.length });
}

async function commitImport(request: Request, env: Env): Promise<Response> {
  if (!authorized(request, env)) return json({ error: "unauthorized" }, 401);
  const data = await readJson(request);
  const staging = await env.DB.prepare("SELECT value FROM app_meta WHERE key='staging_version'").first<{value:string}>();
  if (!data?.version || !staging || staging.value !== String(data.version)) return json({ error: "staging_version_mismatch" }, 409);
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
  const updatedAt = new Date().toISOString();
  await env.DB.batch([
    env.DB.prepare("INSERT OR REPLACE INTO app_meta(key,value) VALUES ('active_version', ?)").bind(String(data.version)),
    env.DB.prepare("INSERT OR REPLACE INTO app_meta(key,value) VALUES ('updated_at', ?)").bind(updatedAt),
    env.DB.prepare("DELETE FROM content_items WHERE version <> ?").bind(String(data.version)),
    env.DB.prepare("DELETE FROM app_meta WHERE key LIKE 'staging_%'"),
  ]);
  await caches.default.delete(new Request(new URL("/api/v1/bootstrap", request.url).toString()));
  return json({ ok: true, version: String(data.version), updatedAt, counts: expected });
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
      } else {
        response = json({ error: "not_found" }, 404);
      }
    } catch (error) {
      response = json({ error: "internal_error", message: error instanceof Error ? error.message : "unknown" }, 500);
    }
    return withCors(response);
  },
};