import os

import requests


BASE_URL = os.getenv("IIOEN_BASE_URL", "http://127.0.0.1:8000")
DEV_RAPIDAPI_SECRET = os.getenv(
    "RAPIDAPI_PROXY_SECRET",
    "iioen_dev_rapidapi_proxy_secret",
)


print("RapidAPI gateway test 1: missing proxy secret...")
missing = requests.get(
    f"{BASE_URL}/rapidapi/health",
    timeout=30,
)
print("Missing secret response:", missing.status_code, missing.text)


print("\nRapidAPI gateway test 2: invalid proxy secret...")
invalid = requests.get(
    f"{BASE_URL}/rapidapi/health",
    headers={
        "X-RapidAPI-Proxy-Secret": "wrong_secret",
        "X-RapidAPI-User": "rapidapi-demo-user",
    },
    timeout=30,
)
print("Invalid secret response:", invalid.status_code, invalid.text)


print("\nRapidAPI gateway test 3: valid proxy secret...")
valid = requests.get(
    f"{BASE_URL}/rapidapi/health",
    headers={
        "X-RapidAPI-Proxy-Secret": DEV_RAPIDAPI_SECRET,
        "X-RapidAPI-User": "rapidapi-demo-user",
        "X-RapidAPI-Host": "iioen-demo.p.rapidapi.com",
    },
    timeout=30,
)
print("Valid secret response:", valid.status_code, valid.text)


if missing.status_code != 403:
    raise SystemExit("Expected missing proxy secret to be blocked with 403.")

if invalid.status_code != 403:
    raise SystemExit("Expected invalid proxy secret to be blocked with 403.")

if valid.status_code != 200:
    raise SystemExit("Expected valid proxy secret to pass with 200.")


print("\nExpected result:")
print("Missing RapidAPI proxy secret is blocked.")
print("Invalid RapidAPI proxy secret is blocked.")
print("Valid RapidAPI proxy secret is accepted.")
print("RapidAPI gateway compatibility layer works.")
