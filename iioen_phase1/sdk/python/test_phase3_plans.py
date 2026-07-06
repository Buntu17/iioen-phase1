import json
import os
from pathlib import Path

import requests

from iioen_client import IIOENClient


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BASE_URL = os.getenv("IIOEN_BASE_URL", "http://127.0.0.1:8000")


def load_env_value(name: str) -> str | None:
    env_path = PROJECT_ROOT / ".env"

    if not env_path.exists():
        return None

    for line in env_path.read_text().splitlines():
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip()

    return None


ADMIN_TOKEN = os.getenv("ADMIN_TOKEN") or load_env_value("ADMIN_TOKEN")

if not ADMIN_TOKEN:
    raise SystemExit("Missing ADMIN_TOKEN. Export it or make sure .env exists.")


admin_headers = {
    "Authorization": f"Bearer {ADMIN_TOKEN}",
    "Content-Type": "application/json",
}


print("Phase 3 test 1: fetching RapidAPI-first plans...")
plans_response = requests.get(
    f"{BASE_URL}/admin/plans",
    headers=admin_headers,
    timeout=30,
)

print("Plans response:", plans_response.status_code)

if not plans_response.ok:
    raise SystemExit(plans_response.text)

plans = plans_response.json()["plans"]
print("Available plans:", ", ".join(plans.keys()))


print("\nPhase 3 test 2: creating Starter tenant...")
tenant_response = requests.post(
    f"{BASE_URL}/admin/tenants",
    headers=admin_headers,
    json={
        "company_name": "IIOEN Phase 3 Starter Test",
        "plan_name": "starter",
        "subscription_status": "active",
    },
    timeout=30,
)

print("Tenant create response:", tenant_response.status_code)

if not tenant_response.ok:
    raise SystemExit(tenant_response.text)

tenant_data = tenant_response.json()

phase3_response_path = PROJECT_ROOT / "phase3_tenant_response.json"
phase3_response_path.write_text(json.dumps(tenant_data, indent=2))

print("Tenant ID:", tenant_data["tenant_id"])
print("Plan:", tenant_data["plan_name"])
print("Subscription status:", tenant_data["subscription_status"])
print("API key length:", len(tenant_data["api_key"]))
print("Signing secret length:", len(tenant_data["signing_secret"]))
print("Saved secrets to phase3_tenant_response.json")


client = IIOENClient(
    base_url=BASE_URL,
    api_key=tenant_data["api_key"],
    signing_secret=tenant_data["signing_secret"],
)


print("\nPhase 3 test 3: checking usage for active Starter tenant...")
usage = client.usage()
print(usage)

assert usage["plan_name"] == "starter"
assert usage["subscription_status"] == "active"
assert usage["monthly_request_limit"] == 100000
assert usage["rate_limit_per_minute"] == 180


print("\nPhase 3 test 4: suspending tenant...")
suspend_response = requests.patch(
    f"{BASE_URL}/admin/tenants/{tenant_data['tenant_id']}/plan",
    headers=admin_headers,
    json={
        "plan_name": "starter",
        "subscription_status": "suspended",
    },
    timeout=30,
)

print("Suspend response:", suspend_response.status_code)

if not suspend_response.ok:
    raise SystemExit(suspend_response.text)

print(suspend_response.json())


print("\nPhase 3 test 5: confirming suspended tenant is blocked...")
try:
    blocked_usage = client.usage()
    print("Unexpected success:", blocked_usage)
    raise SystemExit("Suspended tenant should have been blocked.")
except RuntimeError as error:
    print("Blocked as expected:")
    print(error)


print("\nPhase 3 test 6: upgrading/reactivating tenant to Pro...")
reactivate_response = requests.patch(
    f"{BASE_URL}/admin/tenants/{tenant_data['tenant_id']}/plan",
    headers=admin_headers,
    json={
        "plan_name": "pro",
        "subscription_status": "active",
    },
    timeout=30,
)

print("Reactivate response:", reactivate_response.status_code)

if not reactivate_response.ok:
    raise SystemExit(reactivate_response.text)

print(reactivate_response.json())


print("\nPhase 3 test 7: checking usage for active Pro tenant...")
usage_after_reactivation = client.usage()
print(usage_after_reactivation)

assert usage_after_reactivation["plan_name"] == "pro"
assert usage_after_reactivation["subscription_status"] == "active"
assert usage_after_reactivation["monthly_request_limit"] == 1000000
assert usage_after_reactivation["rate_limit_per_minute"] == 600


print("\nExpected result:")
print("Plans endpoint works.")
print("Plan-based tenant creation works.")
print("Usage includes Phase 3 plan/billing fields.")
print("Suspended tenant is blocked.")
print("Reactivated Pro tenant works.")
