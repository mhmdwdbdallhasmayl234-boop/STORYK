import fs from "node:fs/promises";
import { createHash } from "node:crypto";

const [inputPath, apiBase, adminToken] = process.argv.slice(2);
if (!inputPath || !apiBase || !adminToken) {
  console.error("Usage: node scripts/publish-content.mjs <storyk_data.json> <API_BASE_URL> <ADMIN_TOKEN>");
  process.exit(2);
}
const data = JSON.parse(await fs.readFile(inputPath, "utf8"));
for (const key of ["categories", "statuses", "photoStatuses"]) {
  if (!Array.isArray(data[key])) throw new Error(`Missing array: ${key}`);
}
for (const kind of ["statuses", "photoStatuses"]) {
  for (let i = 0; i < data[kind].length; i++) {
    const id = data[kind][i]?.id;
    if (!Number.isSafeInteger(id) || id < 0) {
      throw new Error(`${kind}[${i}] has an invalid id; expected a non-negative integer. Nothing was published.`);
    }
  }
}
const digest = createHash("sha256").update(JSON.stringify(data)).digest("hex").slice(0, 16);
const version = `${data.version || "storyk"}-${digest}`;
const headers = { "content-type": "application/json", authorization: `Bearer ${adminToken}` };

const health = await fetch(new URL("/api/v1/health", apiBase));
if (health.ok) {
  const current = await health.json();
  if (current.version === version) {
    console.log(JSON.stringify({ ok: true, unchanged: true, version }));
    process.exit(0);
  }
}

async function post(path, payload) {
  const response = await fetch(new URL(path, apiBase), { method: "POST", headers, body: JSON.stringify(payload) });
  const body = await response.text();
  if (!response.ok) throw new Error(`${path} failed (${response.status}): ${body}`);
  return body ? JSON.parse(body) : {};
}

const counts = {
  categories: data.categories.length,
  statuses: data.statuses.length,
  photoStatuses: data.photoStatuses.length,
};
const started = await post("/api/v1/admin/import/start", { version, counts });
const lockToken = started.lockToken;
if (typeof lockToken !== "string" || !lockToken) throw new Error("Import lock token missing; refusing to continue.");
for (const kind of ["categories", "statuses", "photoStatuses"]) {
  const items = data[kind];
  for (let offset = 0; offset < items.length; offset += 80) {
    await post("/api/v1/admin/import/chunk", {
      version, lockToken, kind, offset, items: items.slice(offset, offset + 80),
    });
  }
}
const result = await post("/api/v1/admin/import/commit", { version, lockToken });
console.log(JSON.stringify({ ...result, counts }, null, 2));