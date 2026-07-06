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
    "X-RapidAPI-User": "rapidapi-launch-polish-user",
    "X-RapidAPI-Host": "iioen-demo.p.rapidapi.com",
}


print("Launch polish test 1: public listing...")
listing = requests.get(
    f"{BASE_URL}/rapidapi/public/listing",
    timeout=30,
)
print("Listing response:", listing.status_code, listing.text)

if listing.status_code != 200:
    raise SystemExit("Public listing endpoint failed.")

listing_data = listing.json()
assert listing_data["name"] == "IIOEN"
assert listing_data["launch_mode"] == "RapidAPI-first"


print("\nLaunch polish test 2: public endpoint reference...")
endpoints = requests.get(
    f"{BASE_URL}/rapidapi/public/endpoints",
    timeout=30,
)
print("Endpoints response:", endpoints.status_code, endpoints.text)

if endpoints.status_code != 200:
    raise SystemExit("Public endpoints reference failed.")

endpoint_paths = [item["path"] for item in endpoints.json()["endpoints"]]
assert "/rapidapi/v1/encrypt" in endpoint_paths
assert "/rapidapi/v1/decrypt" in endpoint_paths
assert "/rapidapi/v1/redact" in endpoint_paths
assert "/rapidapi/v1/usage" in endpoint_paths


print("\nLaunch polish test 3: public examples...")
examples = requests.get(
    f"{BASE_URL}/rapidapi/public/examples",
    timeout=30,
)
print("Examples response:", examples.status_code, examples.text)

if examples.status_code != 200:
    raise SystemExit("Public examples endpoint failed.")

examples_data = examples.json()["examples"]
assert "encrypt" in examples_data
assert "redact" in examples_data


print("\nLaunch polish test 4: public launch checklist...")
checklist = requests.get(
    f"{BASE_URL}/rapidapi/public/launch-checklist",
    timeout=30,
)
print("Checklist response:", checklist.status_code, checklist.text)

if checklist.status_code != 200:
    raise SystemExit("Public launch checklist endpoint failed.")

assert checklist.json()["launch_mode"] == "RapidAPI-first"


print("\nLaunch polish test 5: protected RapidAPI health still blocks missing secret...")
missing_secret = requests.get(
    f"{BASE_URL}/rapidapi/health",
    timeout=30,
)
print("Missing secret health response:", missing_secret.status_code, missing_secret.text)

if missing_secret.status_code != 403:
    raise SystemExit("Protected RapidAPI health should block missing proxy secret.")


print("\nLaunch polish test 6: protected RapidAPI health accepts valid secret...")
valid_health = requests.get(
    f"{BASE_URL}/rapidapi/health",
    headers=rapidapi_headers,
    timeout=30,
)
print("Valid health response:", valid_health.status_code, valid_health.text)

if valid_health.status_code != 200:
    raise SystemExit("Protected RapidAPI health should pass with valid proxy secret.")


print("\nLaunch polish test 7: protected usage endpoint works...")
usage = requests.get(
    f"{BASE_URL}/rapidapi/v1/usage",
    headers=rapidapi_headers,
    timeout=30,
)
print("Usage response:", usage.status_code, usage.text)

if usage.status_code != 200:
    raise SystemExit("Protected RapidAPI usage endpoint failed.")

usage_data = usage.json()
assert usage_data["plan_name"] in ["free", "starter", "pro", "business", "enterprise"]
assert usage_data["subscription_status"] in ["trialing", "active"]


print("\nExpected result:")
print("Public listing endpoint works.")
print("Public endpoint reference works.")
print("Public example payload endpoint works.")
print("Public launch checklist works.")
print("Protected RapidAPI health still blocks missing proxy secret.")
print("Protected RapidAPI health accepts valid proxy secret.")
print("Protected RapidAPI usage endpoint works.")
print("RapidAPI launch polish layer works.")
