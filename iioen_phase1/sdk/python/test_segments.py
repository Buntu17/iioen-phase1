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


payment_data = {
    "customer": "Segment Test User",
    "invoice_id": "INV-SEG-001",
    "amount": 499,
    "currency": "ZAR",
    "card_token": "tok_demo_segmented_payment",
}


aad = {
    "purpose": "segment-test",
    "app": "iioen-python-sdk",
}


print("Encrypting under segment='payments'...")
encrypted = client.encrypt(
    payment_data,
    aad=aad,
    segment="payments",
    environment="production",
)

print(encrypted)

envelope = encrypted["envelope"]

print("\nVerifying envelope segment metadata...")
print(client.verify(envelope))


print("\nDecrypting with correct segment='payments'...")
correct = client.decrypt(
    envelope,
    aad=aad,
    segment="payments",
    environment="production",
)

print(correct)


print("\nTrying to decrypt with wrong segment='support'...")
try:
    wrong = client.decrypt(
        envelope,
        aad=aad,
        segment="support",
        environment="production",
    )
    print("Unexpected success:", wrong)
except RuntimeError as error:
    print("Blocked as expected:")
    print(error)


print("\nExpected result:")
print("Correct segment should decrypt.")
print("Wrong segment should fail because the segment context is bound into AAD.")
