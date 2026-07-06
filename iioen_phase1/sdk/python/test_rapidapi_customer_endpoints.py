import os

import requests


BASE_URL = os.getenv("IIOEN_BASE_URL", "http://127.0.0.1:8000")
DEV_RAPIDAPI_SECRET = os.getenv(
    "RAPIDAPI_PROXY_SECRET",
    "iioen_dev_rapidapi_proxy_secret",
)


rapidapi_headers = {
    "Content-Type": "application/json",
    "X-RapidAPI-Proxy-Secret": DEV_RAPIDAPI_SECRET,
    "X-RapidAPI-User": "rapidapi-customer-test-user",
    "X-RapidAPI-Host": "iioen-demo.p.rapidapi.com",
}


aad = {
    "purpose": "rapidapi-customer-endpoint-test",
    "client": "rapidapi",
}


data = {
    "customer": "RapidAPI Test Customer",
    "email": "rapidapi.customer@example.com",
    "amount": 299,
    "currency": "ZAR",
    "card_token": "tok_rapidapi_demo_only",
}


print("RapidAPI customer test 1: usage auto-provisions tenant...")
usage_response = requests.get(
    f"{BASE_URL}/rapidapi/v1/usage",
    headers=rapidapi_headers,
    timeout=30,
)

print("Usage response:", usage_response.status_code, usage_response.text)

if not usage_response.ok:
    raise SystemExit(usage_response.text)

usage = usage_response.json()

print("Tenant ID:", usage["tenant_id"])
print("Plan:", usage["plan_name"])
print("Subscription:", usage["subscription_status"])


print("\nRapidAPI customer test 2: encrypt...")
encrypt_response = requests.post(
    f"{BASE_URL}/rapidapi/v1/encrypt",
    headers=rapidapi_headers,
    json={
        "data": data,
        "aad": aad,
        "segment": "payments",
        "environment": "production",
        "redact_preview": True,
    },
    timeout=30,
)

print("Encrypt response:", encrypt_response.status_code, encrypt_response.text)

if not encrypt_response.ok:
    raise SystemExit(encrypt_response.text)

encrypted = encrypt_response.json()
envelope = encrypted["envelope"]

assert envelope["segment"] == "payments"
assert envelope["environment"] == "production"
assert encrypted["redacted_preview"] is not None


print("\nRapidAPI customer test 3: verify...")
verify_response = requests.post(
    f"{BASE_URL}/rapidapi/v1/verify",
    headers=rapidapi_headers,
    json={
        "envelope": envelope,
    },
    timeout=30,
)

print("Verify response:", verify_response.status_code, verify_response.text)

if not verify_response.ok:
    raise SystemExit(verify_response.text)

verify = verify_response.json()
assert verify["valid_shape"] is True
assert verify["segment"] == "payments"


print("\nRapidAPI customer test 4: decrypt...")
decrypt_response = requests.post(
    f"{BASE_URL}/rapidapi/v1/decrypt",
    headers=rapidapi_headers,
    json={
        "envelope": envelope,
        "aad": aad,
        "segment": "payments",
        "environment": "production",
    },
    timeout=30,
)

print("Decrypt response:", decrypt_response.status_code, decrypt_response.text)

if not decrypt_response.ok:
    raise SystemExit(decrypt_response.text)

decrypted = decrypt_response.json()
assert decrypted["data"]["customer"] == data["customer"]
assert decrypted["data"]["amount"] == data["amount"]


print("\nRapidAPI customer test 5: redact...")
redact_response = requests.post(
    f"{BASE_URL}/rapidapi/v1/redact",
    headers=rapidapi_headers,
    json={
        "data": data,
    },
    timeout=30,
)

print("Redact response:", redact_response.status_code, redact_response.text)

if not redact_response.ok:
    raise SystemExit(redact_response.text)

redacted = redact_response.json()
assert redacted["policy"] == "IIOEN_REDACT_BASIC_V1"


print("\nRapidAPI customer test 6: wrong segment should fail...")
wrong_segment_response = requests.post(
    f"{BASE_URL}/rapidapi/v1/decrypt",
    headers=rapidapi_headers,
    json={
        "envelope": envelope,
        "aad": aad,
        "segment": "support",
        "environment": "production",
    },
    timeout=30,
)

print("Wrong segment response:", wrong_segment_response.status_code, wrong_segment_response.text)

if wrong_segment_response.status_code == 200:
    raise SystemExit("Wrong segment decrypt should have failed.")


print("\nExpected result:")
print("RapidAPI usage endpoint works.")
print("RapidAPI encrypt works.")
print("RapidAPI verify works.")
print("RapidAPI decrypt works.")
print("RapidAPI redact works.")
print("Wrong segment decrypt is blocked.")
print("RapidAPI customer-facing endpoints work.")
