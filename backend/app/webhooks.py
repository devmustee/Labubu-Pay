"""Provider webhooks — signature verification only; update withdrawal status in DB."""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import FiatWithdrawal

webhook_router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])


def _verify_paystack_signature(raw_body: bytes, signature: str | None) -> bool:
    if settings.webhooks_insecure_dev and settings.env == "development":
        return True
    if not settings.paystack_webhook_secret or not signature:
        return False
    digest = hmac.new(
        settings.paystack_webhook_secret.encode(),
        raw_body,
        hashlib.sha512,
    ).hexdigest()
    return hmac.compare_digest(digest, signature)


def _verify_flutterwave_hash(provided: str | None) -> bool:
    if settings.webhooks_insecure_dev and settings.env == "development":
        return True
    if not settings.flutterwave_webhook_secret_hash or not provided:
        return False
    return hmac.compare_digest(settings.flutterwave_webhook_secret_hash, provided)


@webhook_router.post("/paystack")
async def paystack_webhook(
    request: Request,
    db: Session = Depends(get_db),
    x_paystack_signature: str | None = Header(default=None, alias="x-paystack-signature"),
):
    raw = await request.body()
    if not _verify_paystack_signature(raw, x_paystack_signature):
        raise HTTPException(status_code=401, detail="Invalid signature")

    try:
        event = json.loads(raw.decode() or "{}")
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON") from exc
    # Example: transfer.success / transfer.failed — adjust to your integration.
    data = event.get("data") or {}
    reference = data.get("reference") or data.get("transfer_code")

    if reference:
        row = db.scalar(select(FiatWithdrawal).where(FiatWithdrawal.provider_reference == reference))
        if row:
            if event.get("event", "").endswith("success") or data.get("status") == "success":
                row.status = "completed"
            elif "fail" in str(event.get("event", "")).lower() or data.get("status") == "failed":
                row.status = "failed"
            db.commit()

    return {"received": True}


@webhook_router.post("/flutterwave")
async def flutterwave_webhook(
    request: Request,
    db: Session = Depends(get_db),
    verif_hash: str | None = Header(default=None, alias="verif-hash"),
):
    if not _verify_flutterwave_hash(verif_hash):
        raise HTTPException(status_code=401, detail="Invalid verif-hash")

    try:
        payload = await request.json()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail="Invalid JSON") from exc
    data = payload.get("data") or {}
    reference = data.get("reference") or data.get("id")

    if reference:
        row = db.scalar(select(FiatWithdrawal).where(FiatWithdrawal.provider_reference == str(reference)))
        if row:
            status = str(data.get("status", "")).lower()
            if status in ("successful", "success", "completed"):
                row.status = "completed"
            elif status in ("failed", "failure"):
                row.status = "failed"
            db.commit()

    return {"received": True}
