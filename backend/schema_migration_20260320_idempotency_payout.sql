-- Run on existing databases that were created from an older schema.sql.
ALTER TABLE fiat_withdrawals ADD COLUMN IF NOT EXISTS provider VARCHAR(32) NOT NULL DEFAULT 'stub';
ALTER TABLE fiat_withdrawals ADD COLUMN IF NOT EXISTS provider_reference VARCHAR(128);
CREATE INDEX IF NOT EXISTS idx_fiat_withdrawals_provider_reference ON fiat_withdrawals(provider_reference);

CREATE TABLE IF NOT EXISTS idempotency_records (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id UUID NOT NULL REFERENCES users(id),
  idempotency_key VARCHAR(128) NOT NULL,
  scope VARCHAR(64) NOT NULL,
  body_fingerprint VARCHAR(64) NOT NULL,
  response_status INTEGER NOT NULL,
  response_body JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (user_id, idempotency_key, scope)
);
CREATE INDEX IF NOT EXISTS idx_idempotency_user_scope ON idempotency_records(user_id, scope);
