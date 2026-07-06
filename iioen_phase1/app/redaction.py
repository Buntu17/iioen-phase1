import copy
import re
from typing import Any


EMAIL_PATTERN = re.compile(r"([a-zA-Z0-9_.+-])([a-zA-Z0-9_.+-]*)(@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)")
CARD_PATTERN = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
SA_ID_PATTERN = re.compile(r"\b\d{13}\b")
PHONE_PATTERN = re.compile(r"(\+?\d[\d\s().-]{7,}\d)")
SECRET_PATTERN = re.compile(
    r"(?i)\b(api[_-]?key|secret|token|password|passcode|private[_-]?key|access[_-]?token)\b"
)


SENSITIVE_KEYWORDS = {
    "password",
    "passcode",
    "pin",
    "token",
    "secret",
    "api_key",
    "apikey",
    "access_token",
    "refresh_token",
    "private_key",
    "card_number",
    "credit_card",
    "debit_card",
    "cvv",
    "cvc",
    "id_number",
    "identity_number",
    "ssn",
    "tax_number",
    "passport_number",
    "bank_account",
    "account_number",
}


def mask_email(value: str) -> str:
    def replacer(match):
        first = match.group(1)
        domain = match.group(3)
        return f"{first}***{domain}"

    return EMAIL_PATTERN.sub(replacer, value)


def mask_card(value: str) -> str:
    def replacer(match):
        raw = match.group(0)
        digits = re.sub(r"\D", "", raw)

        if len(digits) < 13 or len(digits) > 19:
            return raw

        return f"[REDACTED_CARD ending {digits[-4:]}]"

    return CARD_PATTERN.sub(replacer, value)


def mask_sa_id(value: str) -> str:
    return SA_ID_PATTERN.sub("[REDACTED_ID_NUMBER]", value)


def mask_phone(value: str) -> str:
    def replacer(match):
        raw = match.group(0)
        digits = re.sub(r"\D", "", raw)

        if len(digits) < 8:
            return raw

        return f"[REDACTED_PHONE ending {digits[-3:]}]"

    return PHONE_PATTERN.sub(replacer, value)


def redact_string(value: str) -> str:
    redacted = value
    redacted = mask_email(redacted)
    redacted = mask_card(redacted)
    redacted = mask_sa_id(redacted)
    redacted = mask_phone(redacted)
    return redacted


def is_sensitive_key(key: str) -> bool:
    normalised = key.lower().replace("-", "_").strip()

    if normalised in SENSITIVE_KEYWORDS:
        return True

    if SECRET_PATTERN.search(normalised):
        return True

    return False


def redact_value(value: Any, key_hint: str | None = None) -> Any:
    if key_hint and is_sensitive_key(key_hint):
        return "[REDACTED]"

    if isinstance(value, dict):
        return {
            key: redact_value(inner_value, key_hint=key)
            for key, inner_value in value.items()
        }

    if isinstance(value, list):
        return [redact_value(item) for item in value]

    if isinstance(value, str):
        return redact_string(value)

    return value


def redact_payload(data: Any) -> dict[str, Any]:
    original = copy.deepcopy(data)
    redacted = redact_value(original)

    return {
        "redacted": redacted,
        "policy": "IIOEN_REDACT_BASIC_V1",
        "note": "Sensitive fields are masked for safer logs, previews, dashboards, and support workflows.",
    }
