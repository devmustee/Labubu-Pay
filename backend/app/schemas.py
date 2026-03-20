from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class OTPRequest(BaseModel):
    phone_number: str = Field(min_length=10, max_length=20)


class OTPVerify(BaseModel):
    phone_number: str
    otp_code: str = Field(min_length=4, max_length=8)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: UUID


class MeResponse(BaseModel):
    user_id: UUID
    phone_number: str
    kyc_tier: str


class WalletResponse(BaseModel):
    chain: str
    address: str


class TransferRequest(BaseModel):
    recipient_phone: str
    asset: str
    amount: float = Field(gt=0)


class TransferResponse(BaseModel):
    transfer_id: UUID
    status: str
    recipient_registered: bool


class ConversionQuoteRequest(BaseModel):
    from_asset: str
    amount: float = Field(gt=0)


class ConversionQuoteResponse(BaseModel):
    quote_id: UUID
    rate: float
    fee_amount: float
    receive_ngn: float
    expires_at: datetime


class ConversionExecuteRequest(BaseModel):
    quote_id: UUID


class BankWithdrawalRequest(BaseModel):
    amount_ngn: float = Field(gt=0)
    bank_code: str
    account_number: str
    narration: str | None = None


class BankWithdrawalResponse(BaseModel):
    withdrawal_id: UUID
    status: str
