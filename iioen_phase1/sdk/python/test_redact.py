import os

from iioen_client import IIOENClient


BASE_URL = os.getenv("IIOEN_BASE_URL", "http://127.0.0.1:8000")
API_KEY = os.getenv("IIOEN_API_KEY")
SIGNING_SECRET = os.getenv("IIOEN_SIGNING_SECRET")


if not API_KEY or not SIGNING_SECRET:
    raise SystemExit(
        "Missing IIOEN_API_KEY or IIOEN_SIGNING_SECRET. "
        "Export them before running this script."
    )


client = IIOENClient(
    base_url=BASE_URL,
    api_key=API_KEY,
    signing_secret=SIGNING_SECRET,
)


sample_data = {
    "customer_name": "Phase Two Point Five Test User",
    "email": "phase25@example.com",
    "phone": "+27 82 123 4567",
    "id_number": "9901015009087",
    "card_number": "4111111111111111",
    "api_key": "super-secret-key-should-not-show",
    "notes": [
        "Customer email is phase25@example.com",
        "Card backup 5555555555554444",
    ],
}


print("Testing /v1/redact...")
redacted = client.redact(sample_data)
print(redacted)


print("\nTesting /v1/encrypt with redact_preview=True...")
encrypted = client.encrypt(
    sample_data,
    aad={
        "purpose": "phase-2-5-redact-test",
        "app": "iioen-python-sdk",
    },
    redact_preview=True,
)

print(encrypted)
