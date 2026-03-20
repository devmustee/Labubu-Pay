# Labubu Pay Backend

FastAPI backend for Labubu Pay MVP.

## Domain Modules

- `auth`: OTP login and user onboarding.
- `wallets`: user chain wallet addresses.
- `transfers`: phone-number send flows.
- `conversions`: crypto -> NGN quote and execution.
- `withdrawals`: NGN bank payout requests.
- `ledger`: immutable accounting entries.

## Run

1. Start infra:
   - `docker compose -f infra/docker-compose.yml up -d`
2. Install:
   - `pip install -e backend`
3. Apply schema:
   - `psql postgresql://postgres:postgres@localhost:5432/labubu_pay -f backend/schema.sql`
4. Start API:
   - `uvicorn app.main:app --reload --app-dir backend`

## Security TODO Before Production

- Wire SMS provider for OTP delivery (OTP storage uses Redis when available).
- JWT Bearer auth + `/me` for session.
- Idempotency keys persisted for `transfers/phone`, `conversions/execute`, `withdrawals/bank`.
- Configure Paystack/Flutterwave webhook secrets; keep `WEBHOOKS_INSECURE_DEV=false`.
