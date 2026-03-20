"""Idempotency for money-movement APIs — persisted in PostgreSQL."""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Callable
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import IdempotencyRecord
from app.redis_client import get_redis


def fingerprint_body(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


def get_cached_response(
    db: Session,
    *,
    user_id: UUID,
    idempotency_key: str,
    scope: str,
    body_fingerprint: str,
) -> tuple[int, dict[str, Any]] | None:
    row = db.scalar(
        select(IdempotencyRecord).where(
            IdempotencyRecord.user_id == user_id,
            IdempotencyRecord.idempotency_key == idempotency_key,
            IdempotencyRecord.scope == scope,
        )
    )
    if row is None:
        return None
    if row.body_fingerprint != body_fingerprint:
        raise IdempotencyConflictError("Idempotency key reused with different request body")
    return row.response_status, row.response_body  # type: ignore[return-value]


def run_idempotent(
    db: Session,
    *,
    user_id: UUID,
    idempotency_key: str | None,
    scope: str,
    body_payload: dict[str, Any],
    execute: Callable[[], tuple[int, dict[str, Any]]],
) -> tuple[int, dict[str, Any]]:
    """If idempotency_key is set, dedupe by (user, key, scope) and body hash."""
    if not idempotency_key or not idempotency_key.strip():
        return execute()

    fp = fingerprint_body(body_payload)
    key = idempotency_key.strip()
    cached = get_cached_response(db, user_id=user_id, idempotency_key=key, scope=scope, body_fingerprint=fp)
    if cached is not None:
        return cached

    r = get_redis()
    lock_key = f"idemlock:{user_id}:{scope}:{key}"
    lock_acquired = False
    if r is not None:
        lock_acquired = bool(r.set(lock_key, "1", nx=True, ex=60))
        if not lock_acquired:
            for _ in range(40):
                time.sleep(0.05)
                cached_wait = get_cached_response(
                    db, user_id=user_id, idempotency_key=key, scope=scope, body_fingerprint=fp
                )
                if cached_wait is not None:
                    return cached_wait
            raise IdempotencyInProgressError("Idempotency key already processing; retry shortly")

    try:
        status, body = execute()
        row = IdempotencyRecord(
            user_id=user_id,
            idempotency_key=key,
            scope=scope,
            body_fingerprint=fp,
            response_status=status,
            response_body=body,
        )
        db.add(row)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            cached_after_race = get_cached_response(db, user_id=user_id, idempotency_key=key, scope=scope, body_fingerprint=fp)
            if cached_after_race is not None:
                return cached_after_race
            raise

        return status, body
    finally:
        if r is not None and lock_acquired:
            try:
                r.delete(lock_key)
            except Exception:  # noqa: BLE001
                pass


class IdempotencyInProgressError(Exception):
    """Parallel duplicate idempotency key while originator still holds lock."""


class IdempotencyConflictError(Exception):
    """Same idempotency key with different body."""
