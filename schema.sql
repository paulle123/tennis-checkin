PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS kids (
  id         INTEGER PRIMARY KEY,
  name       TEXT NOT NULL,
  utr        REAL,
  active     INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS attendance (
  id         INTEGER PRIMARY KEY,
  kid_id     INTEGER NOT NULL REFERENCES kids(id),
  day        TEXT NOT NULL,
  present    INTEGER NOT NULL DEFAULT 0 CHECK (present IN (0,1)),
  checked_by TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE (kid_id, day)
);