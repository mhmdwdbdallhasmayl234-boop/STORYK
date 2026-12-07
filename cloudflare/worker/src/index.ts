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
  const meta = await currentVersion(env.DB);
  const etag = '"' + meta.version + '"';
  if (request.headers.get("if-none-match") === etag) {
    return new Response(null, { status: 304, headers: { etag, "cache-control": "no-cache" } });
  }
  const result = await env.DB.prepare(
    "SELECT kind, payload_json FROM content_items WHERE version = ? ORDER BY kind, sort_order, item_id"
  ).bind(meta.version).all<{kind:string;payload_json:string}>();
  const payload: Record<string, unknown[]> = { categories: [], statuses: [], photoStatuses: [] };
  for (const row of result.results) {
    const key = row.kind === "photoStatuses" ? "photoStatuses" : row.kind;
    if (!payload[key]) continue;
    (payload[key] as unknown[]).push(JSON.parse(row.payload_json));
  }
  return json({
    app: "STORYK",
    brand: "استوريك",
    version: meta.version,
    updatedAt: meta.updatedAt,
    language: "ar",
    ...payload,
  }, 200, { etag, "cache-control": "no-cache" });
}

async function importContent(request: Request, env: Env): Promise<Response> {
  const auth = request.headers.get("authorization") || "";
  if (!env.ADMIN_TOKEN || auth !== `Bearer ${env.ADMIN_TOKEN}`) return json({ error: "unauthorized" }, 401);
  let data: any;
  try { data = await request.json(); } catch { return json({ error: "invalid_json" }, 400); }
  if (!Array.isArray(data.categories) || !Array.isArray(data.statuses) || !Array.isArray(data.photoStatuses)) {
    return json({ error: "expected categories, statuses and photoStatuses arrays" }, 400);
  }
  if (data.categories.length > 100 || data.statuses.length > 20000 || data.photoStatuses.length > 10000) {
    return json({ error: "content_limit_exceeded" }, 413);
  }
  const version = String(data.version || new Date().toISOString());
  const updatedAt = new Date().toISOString();
  const entries: Array<{kind:string;id:string;sort:number;payload:string}> = [];
  for (const [kind, list] of [["categories", data.categories], ["statuses", data.statuses], ["photoStatuses", data.photoStatuses]] as const) {
    for (let i = 0; i < list.length; i++) {
      const item = list[i];
      if (!item || item.id === undefined) return json({ error: `invalid_item_${kind}_${i}` }, 400);
      entries.push({ kind, id: String(item.id), sort: i, payload: JSON.stringify(item) });
    }
  }
  const statements = entries.map((item) => env.DB.prepare(
    "INSERT OR REPLACE INTO content_items (version, kind, item_id, sort_order, payload_json) VALUES (?, ?, ?, ?, ?)"
  ).bind(version, item.kind, item.id, item.sort, item.payload));
  for (let i = 0; i < statements.length; i += 40) {
    await env.DB.batch(statements.slice(i, i + 40));
  }
  await env.DB.batch([
    env.DB.prepare("INSERT OR REPLACE INTO app_meta (key, value) VALUES ('active_version', ?)").bind(version),
    env.DB.prepare("INSERT OR REPLACE INTO app_meta (key, value) VALUES ('updated_at', ?)").bind(updatedAt),
    env.DB.prepare("DELETE FROM content_items WHERE version <> ?").bind(version),
  ]);
  return json({ ok: true, version, updatedAt, counts: { categories: data.categories.length, statuses: data.statuses.length, photoStatuses: data.photoStatuses.length } });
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
      } else if (request.method === "POST" && url.pathname === "/api/v1/admin/import") {
        response = await importContent(request, env);
      } else {
        response = json({ error: "not_found" }, 404);
      }
    } catch (error) {
      response = json({ error: "internal_error", message: error instanceof Error ? error.message : "unknown" }, 500);
    }
    return withCors(response);
  },
};