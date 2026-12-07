CREATE TABLE IF NOT EXISTS app_meta (
  key TEXT PRIMARY KEY NOT NULL,
  value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS content_items (
  version TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('categories', 'statuses', 'photoStatuses')),
  item_id TEXT NOT NULL,
  sort_order INTEGER NOT NULL DEFAULT 0,
  payload_json TEXT NOT NULL,
  PRIMARY KEY (version, kind, item_id)
);

CREATE INDEX IF NOT EXISTS idx_content_items_active_order
  ON content_items(version, kind, sort_order);

INSERT OR IGNORE INTO app_meta(key, value) VALUES ('active_version', 'bundled');
INSERT OR IGNORE INTO app_meta(key, value) VALUES ('updated_at', '');
