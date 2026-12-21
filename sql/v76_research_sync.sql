-- Execute as a dedicated database administrator, not the application role.
BEGIN;
CREATE SCHEMA IF NOT EXISTS toan9_khkt;
REVOKE ALL ON SCHEMA toan9_khkt FROM PUBLIC;
CREATE TABLE IF NOT EXISTS toan9_khkt.events_v76 (
  batch text NOT NULL CHECK (batch ~ '^[A-Z][A-Z0-9-]{2,19}$'),
  kind text NOT NULL CHECK (kind IN ('synthetic','study')),
  student_code text NOT NULL CHECK (student_code ~ '^HS[0-9]{2,3}$'),
  task text NOT NULL CHECK (task IN ('DE1','DE2')),
  session_key text NOT NULL CHECK (session_key ~ '^[0-9a-f]{12}$'),
  turn integer NOT NULL CHECK (turn BETWEEN 1 AND 150),
  lesson text NOT NULL CHECK (lesson IN ('b13','b14','b15','b16','b17','unknown')),
  stage text NOT NULL CHECK (stage IN ('exploring','concluded','writing','unknown')),
  channel text NOT NULL CHECK (channel IN ('gemini','verifier','fallback','other')),
  gemini_requested boolean NOT NULL,
  guard_applied boolean NOT NULL,
  hint_level integer NOT NULL CHECK (hint_level BETWEEN 0 AND 3),
  completed boolean NOT NULL,
  closed boolean NOT NULL,
  revision text NOT NULL CHECK (revision ~ '^([0-9a-f]{7,40}|unknown)$'),
  PRIMARY KEY (batch, kind, session_key, turn),
  CHECK (NOT completed OR closed)
);
REVOKE ALL ON TABLE toan9_khkt.events_v76 FROM PUBLIC;
CREATE INDEX IF NOT EXISTS v76_cohort_lookup ON toan9_khkt.events_v76 (batch,kind,student_code,task);
COMMIT;
-- DBA: Create a dedicated non-superuser LOGIN role via secure tooling, then:
-- GRANT CONNECT ON DATABASE your_database TO your_app_role;
-- GRANT USAGE ON SCHEMA toan9_khkt TO your_app_role;
-- GRANT SELECT, INSERT ON toan9_khkt.events_v76 TO your_app_role;
-- Never grant UPDATE, DELETE, DDL, or ownership to the application.
