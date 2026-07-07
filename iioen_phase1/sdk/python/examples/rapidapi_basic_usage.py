import os

from iioen import IIOENClient


client = IIOENClient(
    base_url=os.getenv("IIOEN_BASE_URL", "http://127.0.0.1:8000"),
    rapidapi_key=os.getenv("RAPIDAPI_KEY", "local-dev-rapidapi-key"),
    rapidapi_host=os.getenv("RAPIDAPI_HOST", "iioen-demo.p.rapidapi.com"),

    # Local dev only. RapidAPI normally injects these provider-side headers.
    dev_proxy_secret=os.getenv("RAPIDAPI_PROXY_SECRET", "iioen_dev_rapidapi_proxy_secret"),
    dev_user=os.getenv("RAPIDAPI_USER", "phase4-python-sdk-example-user"),
)


aad = {
    "purpose": "phase4-python-sdk-example",
    "client": "iioen-python-sdk",
}


payload = {
    "customer": "Phase 4 SDK User",
    "email": "phase4.sdk@example.com",
    "amount": 499,
    "currency": "ZAR",
    "card_token": "tok_phase4_demo_only",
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

verified = client.verify(encrypted["envelope"])

print("\nVerified:")
print(verified)

decrypted = client.decrypt(
    encrypted["envelope"],
    aad=aad,
    segment="payments",
    environment="production",
)

print("\nDecrypted:")
print(decrypted)

redacted = client.redact(payload)

print("\nRedacted:")
print(redacted)

usage = client.usage()

print("\nUsage:")
print(usage)
