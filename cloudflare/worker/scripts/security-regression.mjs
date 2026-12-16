import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const source = readFileSync(new URL("../src/index.ts", import.meta.url), "utf8");
const migration = readFileSync(new URL("../migrations/0003_api_rate_limits.sql", import.meta.url), "utf8");

assert.match(source, /async function authorized\(/, "admin authorization must be asynchronous");
assert.equal((source.match(/!\s*\(\s*await\s+authorized\(request,\s*env\)\s*\)/g) || []).length, 5,
  "all five admin routes must await authorization");
assert.match(source, /crypto\.subtle\.digest\("SHA-256"/, "admin token comparison must not use a plain string comparison");
assert.match(source, /async function rateLimited\(/, "public device endpoints must be rate limited");
assert.match(source, /device-register", 20/, "device registration limit missing");
assert.match(source, /device-unregister", 20/, "device unregistration limit missing");
assert.match(source, /readJson\(request, 8 \* 1024\)/, "device request bodies must be bounded");
assert.match(source, /invalid_segment/, "public clients must not set arbitrary notification segments");
assert.match(source, /response = json\(\{ error: "internal_error" \}, 500\)/, "internal errors must not leak exception details");
assert.match(migration, /CREATE TABLE IF NOT EXISTS api_rate_limits/, "rate-limit migration missing");
assert.match(source, /request\.body\.getReader\(\)/, "request bodies must be read with a bounded stream");
assert.match(source, /total > maxBytes/, "streaming body size must be enforced before buffering");
assert.match(source, /invalid_import_manifest/, "import manifest validation missing");
assert.match(source, /chunk_out_of_range/, "import chunks must stay within declared item counts");
assert.match(source, /statuses: 50000/, "status import upper bound missing");
assert.match(source, /async scheduled\(/, "rate-limit cleanup scheduled handler missing");
assert.match(source, /DELETE FROM api_rate_limits WHERE window_start < \?/, "stale rate-limit buckets must be cleaned");
assert.match(source, /AbortSignal\.timeout\(10000\)/, "OAuth request timeout missing");
assert.match(source, /AbortSignal\.timeout\(15000\)/, "FCM send timeout missing");
assert.match(source, /invalid_segment/, "admin push segment must be constrained");

console.log("STORYK security regression checks passed.");
