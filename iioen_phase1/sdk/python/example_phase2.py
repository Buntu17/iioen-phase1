import os

from iioen_client import IIOENClient


BASE_URL = os.getenv("IIOEN_BASE_URL", "http://127.0.0.1:8000")
API_KEY = os.getenv("IIOEN_API_KEY")
SIGNING_SECRET = os.getenv("IIOEN_SIGNING_SECRET")


if not API_KEY or not SIGNING_SECRET:
    raise SystemExit(
        "Missing IIOEN_API_KEY or IIOEN_SIGNING_SECRET. "
        "Export them in the terminal before running this script."
    )


client = IIOENClient(
    base_url=BASE_URL,
    api_key=API_KEY,
    signing_secret=SIGNING_SECRET,
)


sensitive_data = {
    "customer_name": "Phase Two Test User",
    "email": "phase2@example.com",
    "account_number": "1234567890",
    "note": "This should be unreadable if intercepted.",
}


aad = {
    "purpose": "phase-2-security-test",
    "app": "iioen-python-sdk",
}


print("Sending signed encryption request...")
encrypted = client.encrypt(sensitive_data, aad=aad)

print("\nEncrypted envelope:")
print(encrypted)

envelope = encrypted["envelope"]

print("\nVerifying envelope shape...")
print(client.verify(envelope))

print("\nSending signed decryption request...")
decrypted = client.decrypt(envelope, aad=aad)

print("\nDecrypted response:")
print(decrypted)

print("\nUsage:")
print(client.usage())
