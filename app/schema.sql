CREATE TABLE IF NOT EXISTS users (
  id            INTEGER PRIMARY KEY,
  name          TEXT NOT NULL UNIQUE COLLATE NOCASE,
  password_hash TEXT NOT NULL,  -- werkzeug hash, never plaintext
  role          TEXT NOT NULL CHECK (role IN ('admin', 'coach')),
  created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);
