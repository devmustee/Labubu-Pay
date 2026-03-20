"""Phone normalization for identity and OTP keys."""

import re


def normalize_phone(phone: str) -> str:
    """Strip whitespace; keep E.164-ish strings as provided."""
    cleaned = re.sub(r"\s+", "", phone.strip())
    return cleaned
