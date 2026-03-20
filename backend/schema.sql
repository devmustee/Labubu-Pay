CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TYPE kyc_tier AS ENUM ('basic', 'verified');
CREATE TYPE chain AS ENUM ('bep20', 'evm', 'solana');
CREATE TYPE transfer_status AS ENUM ('pending', 'completed', 'claimable', 'failed');

CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  phone_number VARCHAR(20) NOT NULL UNIQUE,
  kyc_tier kyc_tier NOT NULL DEFAULT 'basic',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE wallet_accounts (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id UUID NOT NULL REFERENCES users(id),
  chain chain NOT NULL,
  address VARCHAR(128) NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (chain, address)
);
CREATE INDEX idx_wallet_accounts_user_id ON wallet_accounts(user_id);

CREATE TABLE transfers (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  sender_user_id UUID NOT NULL REFERENCES users(id),
  recipient_phone VARCHAR(20) NOT NULL,
  asset VARCHAR(20) NOT NULL,
  amount NUMERIC(24,8) NOT NULL,
  status transfer_status NOT NULL DEFAULT 'pending',
  claim_token VARCHAR(64),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_transfers_sender_user_id ON transfers(sender_user_id);
CREATE INDEX idx_transfers_recipient_phone ON transfers(recipient_phone);

CREATE TABLE conversion_quotes (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id UUID NOT NULL REFERENCES users(id),
  from_asset VARCHAR(20) NOT NULL,
  to_asset VARCHAR(20) NOT NULL DEFAULT 'NGN',
  amount NUMERIC(24,8) NOT NULL,
  rate NUMERIC(24,8) NOT NULL,
  fee_amount NUMERIC(24,8) NOT NULL,
  expires_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE fiat_withdrawals (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id UUID NOT NULL REFERENCES users(id),
  amount_ngn NUMERIC(24,2) NOT NULL,
  bank_code VARCHAR(16) NOT NULL,
  account_number VARCHAR(20) NOT NULL,
  narration VARCHAR(128) NOT NULL DEFAULT 'Labubu Pay withdrawal',
  status VARCHAR(20) NOT NULL DEFAULT 'pending',
  provider VARCHAR(32) NOT NULL DEFAULT 'stub',
  provider_reference VARCHAR(128),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_fiat_withdrawals_provider_reference ON fiat_withdrawals(provider_reference);

CREATE TABLE idempotency_records (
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
CREATE INDEX idx_idempotency_user_scope ON idempotency_records(user_id, scope);

CREATE TABLE ledger_entries (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id UUID NOT NULL REFERENCES users(id),
  reference VARCHAR(64) NOT NULL,
  direction VARCHAR(8) NOT NULL CHECK (direction in ('debit', 'credit')),
  asset VARCHAR(20) NOT NULL,
  amount NUMERIC(24,8) NOT NULL,
  memo TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_ledger_entries_user_id ON ledger_entries(user_id);
CREATE INDEX idx_ledger_entries_reference ON ledger_entries(reference);
