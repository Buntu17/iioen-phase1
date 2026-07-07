import os

from iioen import IIOENClient
from iioen.errors import IIOENAPIError


client = IIOENClient(
    base_url=os.getenv("IIOEN_BASE_URL", "http://127.0.0.1:8000"),
    rapidapi_key=os.getenv("RAPIDAPI_KEY", "local-dev-rapidapi-key"),
    rapidapi_host=os.getenv("RAPIDAPI_HOST", "iioen-demo.p.rapidapi.com"),

    # Local dev only. RapidAPI normally injects these provider-side headers.
    dev_proxy_secret=os.getenv("RAPIDAPI_PROXY_SECRET", "iioen_dev_rapidapi_proxy_secret"),
    dev_user=os.getenv("RAPIDAPI_USER", "phase4-python-sdk-test-user"),
)


aad = {
    "purpose": "phase4-rapidapi-sdk-test",
    "client": "iioen-python-sdk",
}


payload = {
    "customer": "Phase 4 Integration User",
    "email": "phase4.integration@example.com",
    "amount": 299,
    "currency": "ZAR",
    "card_token": "tok_phase4_integration_demo",
}


print("Phase 4 RapidAPI SDK test 1: usage...")
usage = client.usage()
print(usage)

assert usage["plan_name"] in ["free", "starter", "pro", "business", "enterprise"]


print("\nPhase 4 RapidAPI SDK test 2: encrypt...")
encrypted = client.encrypt(
    payload,
    aad=aad,
    segment="payments",
    environment="production",
    redact_preview=True,
)

print(encrypted)

assert "envelope" in encrypted
assert encrypted["envelope"]["segment"] == "payments"
assert encrypted["redacted_preview"] is not None


print("\nPhase 4 RapidAPI SDK test 3: verify...")
verified = client.verify(encrypted["envelope"])
print(verified)

assert verified["valid_shape"] is True
assert verified["segment"] == "payments"


print("\nPhase 4 RapidAPI SDK test 4: decrypt...")
decrypted = client.decrypt(
    encrypted["envelope"],
    aad=aad,
    segment="payments",
    environment="production",
)

print(decrypted)

assert decrypted["data"]["customer"] == payload["customer"]
assert decrypted["data"]["amount"] == payload["amount"]


print("\nPhase 4 RapidAPI SDK test 5: redact...")
redacted = client.redact(payload)
print(redacted)

assert redacted["policy"] == "IIOEN_REDACT_BASIC_V1"


print("\nPhase 4 RapidAPI SDK test 6: wrong segment should fail...")
try:
    client.decrypt(
        encrypted["envelope"],
        aad=aad,
        segment="support",
        environment="production",
    )
    raise SystemExit("Wrong segment decrypt should have failed.")
except IIOENAPIError as error:
    print("Blocked as expected:")
    print(error)


print("\nExpected result:")
print("Python SDK usage works.")
print("Python SDK encrypt works.")
print("Python SDK verify works.")
print("Python SDK decrypt works.")
print("Python SDK redact works.")
print("Python SDK wrong segment decrypt is blocked.")
print("Phase 4 RapidAPI-first Python SDK works.")
