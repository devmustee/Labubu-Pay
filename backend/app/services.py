import random
import secrets
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.phone import normalize_phone
from app.providers.payout import get_payout_provider
from app.redis_client import get_redis
from app.models import (
    Chain,
    ConversionQuote,
    FiatWithdrawal,
    LedgerEntry,
    Transfer,
    TransferStatus,
    User,
    WalletAccount,
)


class AuthService:
    def __init__(self):
        self._otp_store: dict[str, str] = {}

    def _generate_otp(self) -> str:
        if settings.env == "development":
            return settings.dev_otp_fixed
        return f"{random.randint(0, 999999):06d}"

    def request_otp(self, phone_number: str) -> str:
        phone = normalize_phone(phone_number)
        code = self._generate_otp()
        r = get_redis()
        if r is not None:
            r.setex(f"otp:{phone}", settings.otp_ttl_seconds, code)
        else:
            self._otp_store[phone] = code
        # TODO: integrate SMS provider (Termii, AfricasTalking, Twilio).
        return code

    def verify_otp(self, db: Session, phone_number: str, otp_code: str) -> User:
        phone = normalize_phone(phone_number)
        r = get_redis()
        if r is not None:
            expected = r.get(f"otp:{phone}")
        else:
            expected = self._otp_store.get(phone)
        if expected != otp_code:
            raise ValueError("Invalid OTP")
        if r is not None:
            r.delete(f"otp:{phone}")
        else:
            self._otp_store.pop(phone, None)

        user = db.scalar(select(User).where(User.phone_number == phone))
        if user is None:
            user = User(phone_number=phone)
            db.add(user)
            db.flush()
            for chain in [Chain.BEP20, Chain.EVM, Chain.SOLANA]:
                wallet = WalletAccount(
                    user_id=user.id,
                    chain=chain,
                    address=f"{chain.value}_{secrets.token_hex(16)}",
                )
                db.add(wallet)
        db.commit()
        db.refresh(user)
        return user


class WalletService:
    @staticmethod
    def list_wallets(db: Session, user_id: UUID) -> list[WalletAccount]:
        result = db.scalars(select(WalletAccount).where(WalletAccount.user_id == user_id)).all()
        return result


class TransferService:
    @staticmethod
    def send_to_phone(db: Session, sender_user_id: UUID, recipient_phone: str, asset: str, amount: float) -> Transfer:
        recipient_phone_n = normalize_phone(recipient_phone)
        recipient = db.scalar(select(User).where(User.phone_number == recipient_phone_n))
        status = TransferStatus.COMPLETED if recipient else TransferStatus.CLAIMABLE
        claim_token = None if recipient else secrets.token_urlsafe(24)

        transfer = Transfer(
            sender_user_id=sender_user_id,
            recipient_phone=recipient_phone_n,
            asset=asset.upper(),
            amount=amount,
            status=status,
            claim_token=claim_token,
        )
        db.add(transfer)
        db.flush()

        db.add(
            LedgerEntry(
                user_id=sender_user_id,
                reference=str(transfer.id),
                direction="debit",
                asset=asset.upper(),
                amount=amount,
                memo="P2P send",
            )
        )
        if recipient:
            db.add(
                LedgerEntry(
                    user_id=recipient.id,
                    reference=str(transfer.id),
                    direction="credit",
                    asset=asset.upper(),
                    amount=amount,
                    memo="P2P receive",
                )
            )
        db.commit()
        db.refresh(transfer)
        return transfer


class ConversionService:
    @staticmethod
    def quote(db: Session, user_id: UUID, from_asset: str, amount: float) -> ConversionQuote:
        # Stub pricing engine. Replace with exchange liquidity quotes.
        ngn_rate = Decimal("1500.00")
        fee_pct = Decimal("0.01")
        amount_dec = Decimal(str(amount))
        fee_amount = amount_dec * fee_pct
        quote = ConversionQuote(
            user_id=user_id,
            from_asset=from_asset.upper(),
            amount=amount,
            rate=float(ngn_rate),
            fee_amount=float(fee_amount),
            expires_at=datetime.utcnow() + timedelta(seconds=30),
        )
        db.add(quote)
        db.commit()
        db.refresh(quote)
        return quote

    @staticmethod
    def execute(db: Session, user_id: UUID, quote_id: UUID) -> ConversionQuote:
        quote = db.get(ConversionQuote, quote_id)
        if not quote or quote.user_id != user_id:
            raise ValueError("Quote not found")
        if quote.expires_at < datetime.utcnow():
            raise ValueError("Quote expired")

        receive_ngn = (Decimal(str(quote.amount)) - Decimal(str(quote.fee_amount))) * Decimal(str(quote.rate))
        db.add(
            LedgerEntry(
                user_id=user_id,
                reference=str(quote.id),
                direction="debit",
                asset=quote.from_asset,
                amount=quote.amount,
                memo="Crypto sold for NGN",
            )
        )
        db.add(
            LedgerEntry(
                user_id=user_id,
                reference=str(quote.id),
                direction="credit",
                asset="NGN",
                amount=float(receive_ngn),
                memo="NGN conversion credit",
            )
        )
        db.commit()
        return quote


class PayoutService:
    @staticmethod
    def withdraw_bank(
        db: Session,
        user_id: UUID,
        amount_ngn: float,
        bank_code: str,
        account_number: str,
        narration: str | None,
    ) -> FiatWithdrawal:
        provider = get_payout_provider()
        amount_kobo = int(round(float(amount_ngn) * 100))
        narr = narration or "Labubu Pay withdrawal"

        withdrawal = FiatWithdrawal(
            user_id=user_id,
            amount_ngn=amount_ngn,
            bank_code=bank_code,
            account_number=account_number,
            narration=narr,
            status="processing",
        )
        db.add(withdrawal)
        db.flush()

        init = provider.initiate_transfer(
            withdrawal_id=withdrawal.id,
            amount_kobo=amount_kobo,
            bank_code=bank_code,
            account_number=account_number,
            narration=narr,
        )
        withdrawal.provider = init.provider
        withdrawal.provider_reference = init.provider_reference

        db.add(
            LedgerEntry(
                user_id=user_id,
                reference=str(withdrawal.id),
                direction="debit",
                asset="NGN",
                amount=amount_ngn,
                memo="Bank withdrawal",
            )
        )
        db.commit()
        db.refresh(withdrawal)
        return withdrawal


auth_service = AuthService()
