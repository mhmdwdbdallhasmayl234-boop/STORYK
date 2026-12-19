// Validated additive merge and post-publish verification for the December 2026 content batch.
import fs from "node:fs/promises";
import { inflateSync } from "node:zlib";

const [sourcePath, packedPath] = process.argv.slice(2);
if (!sourcePath || !packedPath) throw new Error("Expected source JSON and compressed additions paths.");
const source = JSON.parse(await fs.readFile(sourcePath, "utf8"));
const packed = (await fs.readFile(packedPath, "utf8")).trim();
const additions = JSON.parse(inflateSync(Buffer.from(packed, "base64")).toString("utf8"));
if (!Array.isArray(source.categories) || !Array.isArray(source.statuses) ||
    !Array.isArray(source.photoStatuses) || !Array.isArray(additions.statuses)) {
  throw new Error("Invalid STORYK source or additions structure.");
}
if (source.statuses.length !== 4370 || additions.statuses.length !== 300) {
  throw new Error(`Unexpected counts: existing=${source.statuses.length}, additions=${additions.statuses.length}`);
}
const existingIds = new Set(source.statuses.map(x => x.id));
const existingText = new Set(source.statuses.map(x => String(x.text).normalize("NFC").replace(/\\s+/g, " ").trim()));
const addedIds = new Set();
for (const [i, item] of additions.statuses.entries()) {
  if (!Number.isSafeInteger(item.id) || item.id < 40011 || item.id > 40310 ||
      !item.text || typeof item.text !== "string" || !item.cat) {
    throw new Error(`Invalid new status at index ${i}`);
  }
  if (existingIds.has(item.id) || addedIds.has(item.id)) throw new Error(`Duplicate status id ${item.id}`);
  const normalized = item.text.normalize("NFC").replace(/\\s+/g, " ").trim();
  if (existingText.has(normalized)) throw new Error(`Duplicate status text at id ${item.id}`);
  existingText.add(normalized);
  addedIds.add(item.id);
}
const categoryIds = new Set(source.categories.map(x => x.id));
for (const category of [
  { id: "pride", name: "الكبرياء والثقة بالنفس", emoji: "👑" },
  { id: "short", name: "حالات قصيرة قوية", emoji: "⚡" },
]) {
  if (!categoryIds.has(category.id)) source.categories.push(category);
}
const validCategories = new Set(source.categories.map(x => x.id));
for (const item of additions.statuses) {
  if (!validCategories.has(item.cat)) throw new Error(`Unknown category ${item.cat}`);
}
source.statuses.push(...additions.statuses);
if (source.statuses.length !== 4670 || new Set(source.statuses.map(x => x.id)).size !== 4670) {
  throw new Error("Final status count or ID uniqueness check failed.");
}
source.version = "storyk-300-additions-2026-12";
await fs.writeFile(sourcePath, JSON.stringify(source), "utf8");
console.log(JSON.stringify({
  ok: true,
  previousStatuses: 4370,
  addedStatuses: additions.statuses.length,
  finalStatuses: source.statuses.length,
  categories: source.categories.length,
  preservedPhotoStatuses: source.photoStatuses.length,
  firstNewId: 40011,
  lastNewId: 40310
}));
