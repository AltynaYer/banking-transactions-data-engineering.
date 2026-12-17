-- Raw source preserves delivery order and malformed payloads.
CREATE TABLE IF NOT EXISTS source_batch (
  batch_id text PRIMARY KEY,
  sha256 text NOT NULL,
  row_count integer NOT NULL CHECK (row_count > 0)
);
CREATE TABLE IF NOT EXISTS source_event (
  batch_id text NOT NULL REFERENCES source_batch(batch_id),
  row_number integer NOT NULL,
  event_id text, transaction_id text, version text, event_time text,
  customer_id text, channel text, direction text, status text,
  currency text, amount_cents text,
  PRIMARY KEY (batch_id, row_number)
);
CREATE INDEX IF NOT EXISTS source_event_id_idx ON source_event(event_id);
