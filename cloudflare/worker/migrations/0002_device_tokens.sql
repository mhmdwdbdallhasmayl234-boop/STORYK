CREATE TABLE IF NOT EXISTS device_tokens (
  token TEXT PRIMARY KEY NOT NULL,
  segment TEXT NOT NULL DEFAULT 'all',
  updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_device_tokens_segment ON device_tokens(segment);