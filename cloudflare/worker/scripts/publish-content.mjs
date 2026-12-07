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
// A content hash guarantees that ETag changes whenever any published content changes.
const digest = createHash("sha256").update(JSON.stringify(data)).digest("hex").slice(0, 16);
data.version = `${data.version || "storyk"}-${digest}`;
const response = await fetch(new URL("/api/v1/admin/import", apiBase), {
  method: "POST",
  headers: { "content-type": "application/json", authorization: `Bearer ${adminToken}` },
  body: JSON.stringify(data),
});
const body = await response.text();
if (!response.ok) throw new Error(`Import failed (${response.status}): ${body}`);
console.log(body);