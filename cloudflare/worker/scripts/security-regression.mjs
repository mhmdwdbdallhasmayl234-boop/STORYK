import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const source = readFileSync(new URL("../src/index.ts", import.meta.url), "utf8");
const migration = readFileSync(new URL("../migrations/0003_api_rate_limits.sql", import.meta.url), "utf8");
const importLockMigration = readFileSync(new URL("../migrations/0004_import_locks.sql", import.meta.url), "utf8");
const importLockTokenMigration = readFileSync(new URL("../migrations/0005_import_lock_token.sql", import.meta.url), "utf8");
const wrangler = readFileSync(new URL("../wrangler.toml.example", import.meta.url), "utf8");

assert.match(source, /async function authorized\(/, "admin authorization must be asynchronous");
assert.equal((source.match(/!\s*\(\s*await\s+authorized\(request,\s*env\)\s*\)/g) || []).length, 5,
  "all five admin routes must await authorization");
assert.match(source, /crypto\.subtle\.digest\("SHA-256"/, "admin token comparison must not use a plain string comparison");
assert.match(source, /admin-auth-fail", 10/, "failed administrative authentication attempts must be throttled");
assert.match(source, /if \(await rateLimited\(request, env, "admin-auth-fail", 10\)\) return false/, "admin authentication throttle must reject excess guesses");
assert.match(source, /async function rateLimited\(/, "public device endpoints must be rate limited");
assert.match(source, /device-register", 20/, "device registration limit missing");
assert.match(source, /device-unregister", 20/, "device unregistration limit missing");
assert.match(source, /readJson\(request, 8 \* 1024\)/, "device request bodies must be bounded");
assert.match(source, /invalid_segment/, "public clients must not set arbitrary notification segments");
assert.equal((source.match(/!\/\^\[\\x21-\\x7E\]\+\$\/.test\(token\)/g) || []).length, 2,
  "both device endpoints must accept printable ASCII FCM tokens using the correct character range");
assert.match(source, /response = json\(\{ error: "internal_error" \}, 500\)/, "internal errors must not leak exception details");
assert.match(migration, /CREATE TABLE IF NOT EXISTS api_rate_limits/, "rate-limit migration missing");
assert.match(importLockMigration, /CREATE TABLE IF NOT EXISTS import_locks/, "serialized import lock migration missing");
assert.match(importLockTokenMigration, /ADD COLUMN lock_token TEXT NOT NULL/, "import lock token migration missing");
assert.match(importLockMigration, /CHECK \(lock_id = 1\)/, "only one global import lock may exist");
assert.match(importLockMigration, /lease_until INTEGER NOT NULL/, "import lock must expire if an import is abandoned");
assert.match(source, /request\.body\.getReader\(\)/, "request bodies must be read with a bounded stream");
assert.match(source, /total > maxBytes/, "streaming body size must be enforced before buffering");
assert.match(source, /invalid_import_manifest/, "import manifest validation missing");
assert.match(source, /if \(active\?\.value === version\) return json\(\{ error: "version_already_active" \}, 409\)/,
  "import must never delete the active content version");
assert.match(source, /chunk_out_of_range/, "import chunks must stay within declared item counts");
assert.match(source, /another_import_in_progress/, "parallel import starts must be rejected");
assert.match(source, /import_lock_expired/, "expired or superseded import leases must reject chunks and commits");
assert.ok(source.includes("INSERT INTO import_locks(lock_id,version,lease_until,lock_token)"), "imports must acquire a unique fencing token");
assert.ok(source.includes("lock_token=excluded.lock_token"), "lease takeover must rotate the fencing token");
assert.ok(source.includes("data?.lockToken"), "chunk and commit requests must present the fencing token");
assert.ok(source.includes("AND lock_token=? AND lease_until>=?"), "chunk writes and publication must be fenced by the unique token");
assert.ok(source.includes("const stillOwnsLease = await env.DB.prepare("), "chunk endpoint must detect lease loss after its write batch");
assert.match(source, /import_lock_lost_before_publish/, "an import that loses its lease must not publish");
assert.match(source, /DELETE FROM import_locks WHERE lock_id=1 AND version=\\? AND lock_token=\\? AND lease_until>=\\?/, "lock release must also be fenced by the unexpired lease");
assert.match(source, /statuses: 50000/, "status import upper bound missing");
assert.match(source, /async scheduled\(/, "rate-limit cleanup scheduled handler missing");
assert.match(source, /DELETE FROM api_rate_limits WHERE window_start < \?/, "stale rate-limit buckets must be cleaned");
assert.match(source, /AbortSignal\.timeout\(10000\)/, "OAuth request timeout missing");
assert.match(source, /AbortSignal\.timeout\(15000\)/, "FCM send timeout missing");
assert.match(source, /invalid_segment/, "admin push segment must be constrained");
assert.match(source, /admin-send-push", 5/, "authenticated push sends must be rate limited");
assert.match(source, /sendPush\(pushRequest, env, true\)/, "internal import notification must use the trusted internal path");
assert.match(source, /DELETE FROM device_tokens WHERE updated_at < \?/, "stale device registrations must be pruned");
assert.match(source, /120 \* 24 \* 60 \* 60 \* 1000/, "device token retention window must be bounded");

assert.ok(source.includes("https://firebaseappcheck.googleapis.com/v1/jwks"), "Firebase App Check JWKS endpoint missing");
assert.match(source, /crypto\.subtle\.verify\(/, "App Check JWT signature must be cryptographically verified");
assert.match(source, /claims\.iss/, "App Check issuer must be checked");
assert.match(source, /claims\.sub !== appId/, "App Check app ID must be pinned");
assert.match(source, /claims\.iat < now - 2 \* 60 \* 60/, "App Check token issue time must be recent");
assert.match(source, /claims\.exp - claims\.iat > 60 \* 60/, "App Check token lifetime must not exceed one hour");
assert.ok(source.includes("projects/${projectNumber}"), "App Check audience must be pinned to the Firebase project");
assert.equal((source.match(/appCheckAllowed\(request, env\)/g) || []).length, 2, "both device endpoints must enforce App Check rollout policy");
assert.match(wrangler, /FIREBASE_PROJECT_NUMBER = "822881907977"/, "Firebase project number configuration missing");
assert.match(wrangler, /FIREBASE_APP_ID = "1:822881907977:android:c2dc06f5a6e98f107b8fd8"/, "Firebase Android app ID configuration missing");
assert.match(wrangler, /APP_CHECK_ENFORCED = "false"/, "App Check must remain in compatibility mode until the new APK is distributed");


console.log("STORYK security regression checks passed.");
