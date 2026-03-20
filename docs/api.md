# API Contract (MVP)

Base URL: `/api/v1`

## Auth

### `POST /auth/request-otp`

Request:

```json
{ "phone_number": "+2348012345678" }
```

Response:

```json
{ "message": "OTP sent" }
```

### `POST /auth/verify-otp`

Request:

```json
{ "phone_number": "+2348012345678", "otp_code": "123456" }
```

Response:

```json
{
  "access_token": "jwt",
  "token_type": "bearer",
  "user_id": "uuid"
}
```

## Session

All authenticated routes require:

`Authorization: Bearer <access_token>`

### `GET /me`

Response:

```json
{
  "user_id": "uuid",
  "phone_number": "+2348012345678",
  "kyc_tier": "basic"
}
```

## Wallets

### `GET /wallets`

Response:

```json
[
  { "chain": "bep20", "address": "bep20_abcd..." },
  { "chain": "evm", "address": "evm_abcd..." },
  { "chain": "solana", "address": "solana_abcd..." }
]
```

## Transfers

### `POST /transfers/phone`

Optional header (recommended for money movement):

`Idempotency-Key: <unique string per logical operation>`

Request:

```json
{ "recipient_phone": "+2348099999999", "asset": "USDT", "amount": 10 }
```

Response:

```json
{
  "transfer_id": "uuid",
  "status": "completed",
  "recipient_registered": true
}
```

Re-using the same `Idempotency-Key` with a different body returns **409 Conflict**.

## Conversions

### `POST /conversions/quote`

Request:

```json
{ "from_asset": "USDT", "amount": 5 }
```

Response:

```json
{
  "quote_id": "uuid",
  "rate": 1500,
  "fee_amount": 0.05,
  "receive_ngn": 7425,
  "expires_at": "2026-03-20T12:00:00Z"
}
```

### `POST /conversions/execute`

Optional: `Idempotency-Key`

Request:

```json
{ "quote_id": "uuid" }
```

Response:

```json
{ "status": "completed" }
```

## Bank Withdrawals

### `POST /withdrawals/bank`

Optional: `Idempotency-Key`

Request:

```json
{
  "amount_ngn": 5000,
  "bank_code": "058",
  "account_number": "0123456789",
  "narration": "Savings withdrawal"
}
```

Response:

```json
{ "withdrawal_id": "uuid", "status": "processing" }
```

## Webhooks

### `POST /api/v1/webhooks/paystack`

Header: `x-paystack-signature` (HMAC SHA512 of raw body with secret).

### `POST /api/v1/webhooks/flutterwave`

Header: `verif-hash` (must match configured Flutterwave secret hash).

In **local dev only**, you may set `WEBHOOKS_INSECURE_DEV=true` to skip verification (never in production).
