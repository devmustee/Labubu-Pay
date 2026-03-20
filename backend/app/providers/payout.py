"""Bank payout provider abstraction — stub and Paystack-shaped hooks."""

from __future__ import annotations

import secrets
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any
from uuid import UUID


@dataclass
class PayoutInitResult:
    provider: str
    provider_reference: str
    raw_response: dict[str, Any]


class PayoutProvider(ABC):
    """Initiate a transfer to a Nigerian bank account."""

    @abstractmethod
    def initiate_transfer(
        self,
        *,
        withdrawal_id: UUID,
        amount_kobo: int,
        bank_code: str,
        account_number: str,
        narration: str,
        recipient_name: str | None = None,
    ) -> PayoutInitResult:
        ...


class StubPayoutProvider(PayoutProvider):
    """Simulates provider acceptance; use in dev before real keys exist."""

    def initiate_transfer(
        self,
        *,
        withdrawal_id: UUID,
        amount_kobo: int,
        bank_code: str,
        account_number: str,
        narration: str,
        recipient_name: str | None = None,
    ) -> PayoutInitResult:
        ref = f"stub_{secrets.token_hex(8)}"
        return PayoutInitResult(
            provider="stub",
            provider_reference=ref,
            raw_response={
                "withdrawal_id": str(withdrawal_id),
                "amount_kobo": amount_kobo,
                "bank_code": bank_code,
                "account_number": account_number,
                "narration": narration,
                "recipient_name": recipient_name,
                "status": "queued",
            },
        )


def get_payout_provider() -> PayoutProvider:
    """Factory; swap for PaystackTransferProvider when secrets are configured."""
    return StubPayoutProvider()
