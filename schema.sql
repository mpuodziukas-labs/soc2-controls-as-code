-- Evidence store for SOC 2 controls as code.
-- SYNTHETIC evidence only. Written by gen_evidence.py; no real data.
-- Timestamps are UTC text in the form YYYY-MM-DD HH:MM:SS.

CREATE TABLE meta (
  key   TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE systems (
  system          TEXT PRIMARY KEY,
  backup_required INTEGER NOT NULL CHECK (backup_required IN (0, 1))
);

CREATE TABLE users (
  user_id               TEXT PRIMARY KEY,
  email                 TEXT NOT NULL,
  department            TEXT NOT NULL,
  status                TEXT NOT NULL CHECK (status IN ('active', 'terminated')),
  is_privileged         INTEGER NOT NULL DEFAULT 0 CHECK (is_privileged IN (0, 1)),
  hired_at              TEXT NOT NULL,
  training_completed_at TEXT
);

CREATE TABLE mfa_status (
  user_id     TEXT PRIMARY KEY REFERENCES users (user_id),
  method      TEXT CHECK (method IN ('totp', 'webauthn', 'sms')),
  enabled     INTEGER NOT NULL CHECK (enabled IN (0, 1)),
  enrolled_at TEXT
);

CREATE TABLE access_requests (
  request_id   TEXT PRIMARY KEY,
  user_id      TEXT NOT NULL REFERENCES users (user_id),
  role         TEXT NOT NULL,
  system       TEXT NOT NULL REFERENCES systems (system),
  requested_at TEXT NOT NULL,
  approver     TEXT REFERENCES users (user_id),
  approved_at  TEXT,
  status       TEXT NOT NULL CHECK (status IN ('approved', 'pending', 'denied'))
);

CREATE TABLE roles (
  grant_id   TEXT PRIMARY KEY,
  user_id    TEXT NOT NULL REFERENCES users (user_id),
  role       TEXT NOT NULL,
  system     TEXT NOT NULL REFERENCES systems (system),
  granted_at TEXT NOT NULL,
  request_id TEXT REFERENCES access_requests (request_id),
  revoked_at TEXT
);

CREATE TABLE access_reviews (
  review_id    TEXT PRIMARY KEY,
  system       TEXT NOT NULL REFERENCES systems (system),
  reviewer     TEXT NOT NULL REFERENCES users (user_id),
  completed_at TEXT NOT NULL,
  period       TEXT NOT NULL
);

CREATE TABLE terminations (
  termination_id TEXT PRIMARY KEY,
  user_id        TEXT NOT NULL REFERENCES users (user_id),
  terminated_at  TEXT NOT NULL,
  reason         TEXT NOT NULL
);

CREATE TABLE changes (
  change_id    TEXT PRIMARY KEY,
  title        TEXT NOT NULL,
  author       TEXT NOT NULL REFERENCES users (user_id),
  approver     TEXT REFERENCES users (user_id),
  approved_at  TEXT,
  tests_passed INTEGER NOT NULL DEFAULT 0 CHECK (tests_passed IN (0, 1)),
  merged_at    TEXT
);

CREATE TABLE deploys (
  deploy_id   TEXT PRIMARY KEY,
  change_id   TEXT REFERENCES changes (change_id),
  environment TEXT NOT NULL CHECK (environment IN ('prod', 'staging')),
  deployed_at TEXT NOT NULL,
  deployed_by TEXT NOT NULL REFERENCES users (user_id)
);

CREATE TABLE alerts (
  alert_id    TEXT PRIMARY KEY,
  source      TEXT NOT NULL CHECK (source IN ('perimeter', 'endpoint', 'application')),
  severity    TEXT NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),
  raised_at   TEXT NOT NULL,
  triaged_at  TEXT,
  resolved_at TEXT,
  disposition TEXT CHECK (disposition IN ('incident', 'false_positive', 'benign'))
);

CREATE TABLE incidents (
  incident_id    TEXT PRIMARY KEY,
  alert_id       TEXT REFERENCES alerts (alert_id),
  severity       TEXT NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),
  declared_at    TEXT NOT NULL,
  resolved_at    TEXT,
  postmortem_at  TEXT,
  postmortem_ref TEXT
);

CREATE TABLE backups (
  backup_id TEXT PRIMARY KEY,
  system    TEXT NOT NULL REFERENCES systems (system),
  taken_at  TEXT NOT NULL,
  status    TEXT NOT NULL CHECK (status IN ('success', 'failed'))
);

CREATE TABLE restore_tests (
  test_id   TEXT PRIMARY KEY,
  system    TEXT NOT NULL REFERENCES systems (system),
  tested_at TEXT NOT NULL,
  result    TEXT NOT NULL CHECK (result IN ('pass', 'fail'))
);

CREATE TABLE vendors (
  vendor_id        TEXT PRIMARY KEY,
  name             TEXT NOT NULL,
  criticality      TEXT NOT NULL CHECK (criticality IN ('low', 'medium', 'high')),
  onboarded_at     TEXT NOT NULL,
  last_reviewed_at TEXT,
  reviewer         TEXT REFERENCES users (user_id)
);
