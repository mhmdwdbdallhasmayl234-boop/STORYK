CREATE TABLE IF NOT EXISTS import_locks (
  lock_id INTEGER PRIMARY KEY NOT NULL CHECK (lock_id = 1),
  version TEXT NOT NULL,
  lease_until INTEGER NOT NULL
);
