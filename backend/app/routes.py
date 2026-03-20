from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user, get_current_user_id
from app.idempotency import IdempotencyConflictError, IdempotencyInProgressError, run_idempotent
from app.models import User
from app.schemas import (
    BankWithdrawalRequest,
    BankWithdrawalResponse,
    ConversionExecuteRequest,
    ConversionQuoteRequest,
    ConversionQuoteResponse,
    MeResponse,
    OTPRequest,
    OTPVerify,
    TokenResponse,
    TransferRequest,
    TransferResponse,
    WalletResponse,
)
from app.security import create_access_token
from app.services import ConversionService, PayoutService, TransferService, WalletService, auth_service

api_router = APIRouter(prefix="/api/v1")


def _optional_idempotency_key(idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")) -> str | None:
    return idempotency_key


@api_router.post("/auth/request-otp")
def request_otp(payload: OTPRequest):
    auth_service.request_otp(payload.phone_number)
    return {"message": "OTP sent"}


@api_router.post("/auth/verify-otp", response_model=TokenResponse)
def verify_otp(payload: OTPVerify, db: Session = Depends(get_db)):
    try:
        user = auth_service.verify_otp(db, payload.phone_number, payload.otp_code)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    token = create_access_token(str(user.id))
    return TokenResponse(access_token=token, user_id=user.id)


@api_router.get("/me", response_model=MeResponse)
def me(user: User = Depends(get_current_user)):
    return MeResponse(user_id=user.id, phone_number=user.phone_number, kyc_tier=user.kyc_tier.value)


@api_router.get("/wallets", response_model=list[WalletResponse])
def wallets(user_id: UUID = Depends(get_current_user_id), db: Session = Depends(get_db)):
    wallet_rows = WalletService.list_wallets(db, user_id)
    return [WalletResponse(chain=w.chain.value, address=w.address) for w in wallet_rows]


@api_router.post("/transfers/phone")
def send_to_phone(
    payload: TransferRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    idempotency_key: str | None = Depends(_optional_idempotency_key),
):
    body = payload.model_dump(mode="json")

    def execute() -> tuple[int, dict]:
        transfer = TransferService.send_to_phone(db, user_id, payload.recipient_phone, payload.asset, payload.amount)
        resp = TransferResponse(
            transfer_id=transfer.id,
            status=transfer.status.value,
            recipient_registered=transfer.claim_token is None,
        )
        return 200, resp.model_dump(mode="json")

    try:
        status, body_out = run_idempotent(
            db,
            user_id=user_id,
            idempotency_key=idempotency_key,
            scope="transfers.phone",
            body_payload=body,
            execute=execute,
        )
    except IdempotencyConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IdempotencyInProgressError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return JSONResponse(status_code=status, content=body_out)


@api_router.post("/conversions/quote", response_model=ConversionQuoteResponse)
def conversion_quote(
    payload: ConversionQuoteRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    quote = ConversionService.quote(db, user_id, payload.from_asset, payload.amount)
    receive_ngn = (quote.amount - quote.fee_amount) * quote.rate
    return ConversionQuoteResponse(
        quote_id=quote.id,
        rate=quote.rate,
        fee_amount=quote.fee_amount,
        receive_ngn=receive_ngn,
        expires_at=quote.expires_at,
    )


@api_router.post("/conversions/execute")
def conversion_execute(
    payload: ConversionExecuteRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    idempotency_key: str | None = Depends(_optional_idempotency_key),
):
    body = payload.model_dump(mode="json")

    def execute() -> tuple[int, dict]:
        try:
            ConversionService.execute(db, user_id, payload.quote_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return 200, {"status": "completed"}

    try:
        status, body_out = run_idempotent(
            db,
            user_id=user_id,
            idempotency_key=idempotency_key,
            scope="conversions.execute",
            body_payload=body,
            execute=execute,
        )
    except IdempotencyConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IdempotencyInProgressError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return JSONResponse(status_code=status, content=body_out)


@api_router.post("/withdrawals/bank")
def bank_withdrawal(
    payload: BankWithdrawalRequest,
    user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
    idempotency_key: str | None = Depends(_optional_idempotency_key),
):
    body = payload.model_dump(mode="json")

    def execute() -> tuple[int, dict]:
        withdrawal = PayoutService.withdraw_bank(
            db=db,
            user_id=user_id,
            amount_ngn=payload.amount_ngn,
            bank_code=payload.bank_code,
            account_number=payload.account_number,
            narration=payload.narration,
        )
        resp = BankWithdrawalResponse(withdrawal_id=withdrawal.id, status=withdrawal.status)
        return 200, resp.model_dump(mode="json")

    try:
        status, body_out = run_idempotent(
            db,
            user_id=user_id,
            idempotency_key=idempotency_key,
            scope="withdrawals.bank",
            body_payload=body,
            execute=execute,
        )
    except IdempotencyConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except IdempotencyInProgressError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return JSONResponse(status_code=status, content=body_out)
