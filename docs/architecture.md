# Labubu Pay Architecture (MVP)

## High-Level Components

- Mobile app (React Native/Expo)
- Backend API (FastAPI, modular domain services)
- PostgreSQL (source of truth + ledger)
- Redis (OTP, sessions, quote cache, throttling)
- Queue workers (async provider calls and reconciliation)
- External providers:
  - Blockchain RPC (BSC/EVM/Solana)
  - Fiat payout gateway (Paystack/Flutterwave/NIBSS)
  - SMS/Push notification provider
  - KYC provider (BVN/NIN)

## Core Services

- Identity Service:
  - OTP auth
  - Phone normalization and uniqueness
  - KYC tier and transaction limits
- Wallet Service:
  - Chain address provisioning
  - Balance projection
  - On-chain settlement hooks
- Phone Mapping Service:
  - `phone -> user -> wallet(chain)`
  - Recipient claim flow for unregistered numbers
- Conversion Service:
  - Quotes with TTL
  - Conversion execution with ledger postings
- Payout Service:
  - NGN withdrawal orchestration
  - Provider status callbacks
- Ledger Service:
  - Double-entry record keeping
  - Reconciliation and audit exports
- Risk Service:
  - Velocity checks
  - Device/IP/behavioral risk scoring hooks

## Key Flows

### 1) Send Crypto to Phone Number

1. Sender enters phone + asset + amount.
2. Mapping service resolves recipient.
3. If registered:
   - Transfer posts debit/credit ledger entries.
4. If unregistered:
   - Transfer marked claimable with secure claim token.
   - Notification is sent to recipient.

### 2) Crypto to NGN Conversion

1. App requests quote.
2. Conversion service returns rate + fee + expiry.
3. User confirms quote before expiry.
4. Ledger posts crypto debit and NGN credit.

### 3) Bank Withdrawal

1. User submits bank details + NGN amount.
2. Payout service validates limits and KYC tier.
3. Ledger debits NGN.
4. Gateway payout initiated and tracked asynchronously.

## Security Controls

- JWT Bearer auth for user APIs.
- OTP stored in Redis when available (in-process fallback if Redis is down).
- Optional `Idempotency-Key` on money movements; persisted responses + Redis lock to reduce double-submit races when Redis is available.
- PII encryption at rest and in transit.
- Key custody abstraction (MVP custodial, HSM-ready).
- Mandatory 2FA for high-risk withdrawals.
- Fraud flags and monitoring pipeline.

## Compliance Controls

- Tiered limits by KYC level.
- AML transaction screening hooks.
- Full audit trail through immutable ledger entries.
