# Labubu Pay

Labubu Pay is a fintech MVP for Nigeria-focused phone-number-based transfers, crypto custody, crypto-to-NGN conversion, and bank withdrawals.

## Monorepo Structure

- `backend/`: FastAPI backend with domain services, API routes, and SQL schema.
- `mobile/`: React Native (Expo) starter app with core user journeys.
- `admin/`: Admin dashboard starter (Next.js) for ops and compliance workflows.
- `docs/`: Architecture, API, and delivery documentation.
- `infra/`: Docker Compose for local infrastructure.

## MVP Features Implemented

- OTP-based phone registration and login (Redis-backed when available).
- JWT Bearer sessions + `/me` profile.
- Phone number as identity and transfer target.
- Wallet account model for EVM/BEP20/Solana chains.
- P2P transfer intent and claim flow for unregistered users.
- Crypto to NGN quote and conversion execution flow.
- NGN bank withdrawal flow with idempotency-safe request contracts.
- Ledger-first accounting model for auditable balance mutations.
- Basic risk and velocity checks hooks.
- Idempotency keys for transfers, conversion execute, and withdrawals.
- Paystack/Flutterwave webhook endpoints with signature verification (dev bypass flag available).
- Payout provider adapter with stub implementation and `provider_reference` on withdrawals.

## Quick Start

### Backend

1. Create a virtual environment.
2. Install dependencies:
   - `pip install -e .`
3. Run the API:
   - `uvicorn app.main:app --reload --app-dir backend`

### Mobile

1. `cd mobile`
2. `npm install`
3. `npm run start`

### Admin

1. `cd admin`
2. `npm install`
3. `npm run dev`

## Notes

- This repository is a production-ready scaffold and domain blueprint for Phase 1.
- External provider integrations (paystack/flutterwave, chain RPCs, SMS, KYC providers) are represented by interfaces and stubs so teams can connect real vendors safely.
