import os
import sys

import requests


BASE_URL = os.getenv("IIOEN_PUBLIC_BASE_URL")
PROXY_SECRET = os.getenv("RAPIDAPI_PROXY_SECRET")
RAPIDAPI_USER = os.getenv("RAPIDAPI_USER", "deployment-smoke-test-user")
RAPIDAPI_HOST = os.getenv("RAPIDAPI_HOST", "iioen-demo.p.rapidapi.com")


if not BASE_URL:
    raise SystemExit("Missing IIOEN_PUBLIC_BASE_URL.")

BASE_URL = BASE_URL.rstrip("/")


def show(name: str, response: requests.Response):
    print(f"{name}: {response.status_code}")
    print(response.text[:1000])
    print()


def require(condition: bool, message: str):
    if not condition:
        raise SystemExit(message)


print("IIOEN RapidAPI deployment smoke test")
print("------------------------------------")
print(f"Base URL: {BASE_URL}")
print()


health = requests.get(f"{BASE_URL}/health", timeout=30)
show("Public health", health)
require(health.status_code == 200, "Expected /health to return 200.")


listing = requests.get(f"{BASE_URL}/rapidapi/public/listing", timeout=30)
show("Public listing", listing)
require(listing.status_code == 200, "Expected public listing to return 200.")


endpoints = requests.get(f"{BASE_URL}/rapidapi/public/endpoints", timeout=30)
show("Public endpoints", endpoints)
require(endpoints.status_code == 200, "Expected public endpoints to return 200.")


blocked = requests.get(f"{BASE_URL}/rapidapi/health", timeout=30)
show("Protected health without proxy secret", blocked)
require(
    blocked.status_code == 403,
    "Expected protected RapidAPI health to block missing proxy secret with 403.",
)


if not PROXY_SECRET:
    print("RAPIDAPI_PROXY_SECRET not provided.")
    print("Skipping protected success checks.")
    print("Set RAPIDAPI_PROXY_SECRET locally to test protected success behaviour.")
    sys.exit(0)


headers = {
    "X-RapidAPI-Proxy-Secret": PROXY_SECRET,
    "X-RapidAPI-User": RAPIDAPI_USER,
    "X-RapidAPI-Host": RAPIDAPI_HOST,
    "Content-Type": "application/json",
}


protected = requests.get(
    f"{BASE_URL}/rapidapi/health",
    headers=headers,
    timeout=30,
)
show("Protected health with proxy secret", protected)
require(protected.status_code == 200, "Expected protected health to return 200.")


usage = requests.get(
    f"{BASE_URL}/rapidapi/v1/usage",
    headers=headers,
    timeout=30,
)
show("RapidAPI usage", usage)
require(usage.status_code == 200, "Expected RapidAPI usage to return 200.")


encrypt_body = {
    "data": {
        "customer": "Deployment Smoke Test",
        "email": "deployment.smoke@example.com",
        "amount": 199,
        "currency": "ZAR",
        "card_token": "tok_deployment_smoke_demo"
    },
    "aad": {
        "purpose": "deployment-smoke-test"
    },
    "segment": "payments",
    "environment": "production",
    "redact_preview": True
}


encrypted = requests.post(
    f"{BASE_URL}/rapidapi/v1/encrypt",
    headers=headers,
    json=encrypt_body,
    timeout=30,
)
show("RapidAPI encrypt", encrypted)
require(encrypted.status_code == 200, "Expected RapidAPI encrypt to return 200.")

envelope = encrypted.json()["envelope"]


decrypt_body = {
    "envelope": envelope,
    "aad": encrypt_body["aad"],
    "segment": "payments",
    "environment": "production"
}


decrypted = requests.post(
    f"{BASE_URL}/rapidapi/v1/decrypt",
    headers=headers,
    json=decrypt_body,
    timeout=30,
)
show("RapidAPI decrypt", decrypted)
require(decrypted.status_code == 200, "Expected RapidAPI decrypt to return 200.")


wrong_segment_body = {
    "envelope": envelope,
    "aad": encrypt_body["aad"],
    "segment": "support",
    "environment": "production"
}


wrong_segment = requests.post(
    f"{BASE_URL}/rapidapi/v1/decrypt",
    headers=headers,
    json=wrong_segment_body,
    timeout=30,
)
show("Wrong segment decrypt", wrong_segment)
require(
    wrong_segment.status_code != 200,
    "Expected wrong segment decrypt to fail."
)


print("Expected result:")
print("Public health works.")
print("Public listing works.")
print("Protected RapidAPI route blocks missing proxy secret.")
print("Protected RapidAPI route accepts correct proxy secret.")
print("RapidAPI usage works.")
print("RapidAPI encrypt/decrypt works.")
print("Wrong segment decrypt is blocked.")
print("IIOEN public deployment is RapidAPI-ready.")
