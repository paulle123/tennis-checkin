CREATE TABLE IF NOT EXISTS users (
  id            INTEGER PRIMARY KEY,
  name          TEXT NOT NULL UNIQUE COLLATE NOCASE,
  password_hash TEXT NOT NULL,  -- werkzeug hash, never plaintext
  role          TEXT NOT NULL CHECK (role IN ('admin', 'coach')),
  created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Hidden children have active = 0 and are never deleted, so history stays.
CREATE TABLE IF NOT EXISTS kids (
  id       INTEGER PRIMARY KEY,
  name     TEXT NOT NULL,
  utr      REAL,                          -- NULL = not known
  active   INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
  added_by INTEGER REFERENCES users(id)   -- NULL = added by seed-kids
);

CREATE TABLE IF NOT EXISTS attendance (
  id         INTEGER PRIMARY KEY,
  kid_id     INTEGER NOT NULL REFERENCES kids(id),
  day        TEXT NOT NULL,               -- YYYY-MM-DD, America/Chicago
  present    INTEGER NOT NULL CHECK (present IN (0, 1)),
  checked_by INTEGER NOT NULL REFERENCES users(id),
  UNIQUE (kid_id, day)
);

-- Recent failed logins; rows older than 15 minutes are deleted.
CREATE TABLE IF NOT EXISTS login_attempts (
  id           INTEGER PRIMARY KEY,
  address      TEXT NOT NULL,
  name_hash    TEXT NOT NULL,
  attempted_at INTEGER NOT NULL            -- Unix time, seconds
);
CREATE INDEX IF NOT EXISTS idx_login_attempts ON login_attempts (address, attempted_at);
