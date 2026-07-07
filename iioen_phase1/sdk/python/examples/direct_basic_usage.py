import os

from iioen import IIOENDirectClient


client = IIOENDirectClient(
    base_url=os.getenv("IIOEN_BASE_URL", "http://127.0.0.1:8000"),
    api_key=os.getenv("IIOEN_API_KEY", "PASTE_IIOEN_API_KEY"),
    signing_secret=os.getenv("IIOEN_SIGNING_SECRET", "PASTE_IIOEN_SIGNING_SECRET"),
)


aad = {
    "purpose": "phase4-direct-sdk-example",
    "client": "iioen-python-sdk-direct",
}


payload = {
    "customer": "Direct SDK User",
    "email": "direct.sdk@example.com",
    "amount": 799,
    "currency": "ZAR",
}


encrypted = client.encrypt(
    payload,
    aad=aad,
    segment="payments",
    environment="production",
    redact_preview=True,
)

print("Encrypted:")
print(encrypted)

decrypted = client.decrypt(
    encrypted["envelope"],
    aad=aad,
    segment="payments",
    environment="production",
)

print("\nDecrypted:")
print(decrypted)

print("\nUsage:")
print(client.usage())
