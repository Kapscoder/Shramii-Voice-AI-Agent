-- Shared relational schema: PostgreSQL in production/demo DB mode,
-- SQLite uses the same constraints in offline simulation.
CREATE TABLE IF NOT EXISTS customers (
  customer_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  landmark TEXT NOT NULL,
  do_not_call INTEGER NOT NULL DEFAULT 0 CHECK(do_not_call IN (0,1))
);
CREATE TABLE IF NOT EXISTS technicians (
  technician_id TEXT PRIMARY KEY,
  name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS visits (
  visit_id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL REFERENCES customers(customer_id),
  visit_date TEXT NOT NULL,
  problem TEXT,
  landmark TEXT,
  status TEXT NOT NULL CHECK(status IN ('pending','confirmed','cancelled','human','rescheduled')),
  UNIQUE(customer_id,visit_date)
);
CREATE TABLE IF NOT EXISTS waiting_list (
  wait_id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL REFERENCES customers(customer_id),
  visit_date TEXT NOT NULL,
  preferred_slot TEXT NOT NULL,
  priority INTEGER NOT NULL,
  problem TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('waiting','allocated')),
  UNIQUE(customer_id,visit_date)
);
CREATE TABLE IF NOT EXISTS final_schedule (
  visit_id TEXT PRIMARY KEY REFERENCES visits(visit_id),
  technician_id TEXT NOT NULL REFERENCES technicians(technician_id),
  visit_date TEXT NOT NULL,
  slot TEXT NOT NULL CHECK(slot IN ('09:00','11:00','14:00','16:00')),
  UNIQUE(technician_id,visit_date,slot)
);
CREATE TABLE IF NOT EXISTS call_responses (
  event_id TEXT PRIMARY KEY,
  visit_id TEXT NOT NULL REFERENCES visits(visit_id),
  key_pressed TEXT NOT NULL,
  raw_reply TEXT NOT NULL,
  result_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);
