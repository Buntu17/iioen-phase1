import os
from pprint import pprint

import requests
from dotenv import load_dotenv


load_dotenv()

BASE_URL = "http://127.0.0.1:8000"
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN")

if not ADMIN_TOKEN:
    raise RuntimeError("ADMIN_TOKEN missing. Check your .env file.")


admin_headers = {
    "Authorization": f"Bearer {ADMIN_TOKEN}",
    "Content-Type": "application/json",
}


print("Creating tenant...")
create_tenant_response = requests.post(
    f"{BASE_URL}/admin/tenants",
    headers=admin_headers,
    json={
        "company_name": "Phase 1 Test Company",
        "plan_name": "starter",
        "monthly_request_limit": 50000,
    },
    timeout=20,
)
create_tenant_response.raise_for_status()
tenant = create_tenant_response.json()
pprint(tenant)

api_key = tenant["api_key"]
client_headers = {
    "X-IIOEN-API-Key": api_key,
    "Content-Type": "application/json",
}

sensitive_data = {
    "customer_name": "Buntu Test User",
    "email": "test@example.com",
    "account_number": "1234567890",
    "note": "This should be unreadable when encrypted.",
}
aad = {
    "app": "iioen-phase1-test",
    "purpose": "local-build-test",
}

print("\nEncrypting data...")
encrypt_response = requests.post(
    f"{BASE_URL}/v1/encrypt",
    headers=client_headers,
    json={"data": sensitive_data, "aad": aad},
    timeout=20,
)
encrypt_response.raise_for_status()
encrypted = encrypt_response.json()
pprint(encrypted)

envelope = encrypted["envelope"]

print("\nVerifying envelope shape...")
verify_response = requests.post(
    f"{BASE_URL}/v1/verify",
    headers=client_headers,
    json={"envelope": envelope},
    timeout=20,
)
verify_response.raise_for_status()
pprint(verify_response.json())

print("\nDecrypting data...")
decrypt_response = requests.post(
    f"{BASE_URL}/v1/decrypt",
    headers=client_headers,
    json={"envelope": envelope, "aad": aad},
    timeout=20,
)
decrypt_response.raise_for_status()
pprint(decrypt_response.json())

print("\nChecking usage...")
usage_response = requests.get(
    f"{BASE_URL}/v1/usage",
    headers=client_headers,
    timeout=20,
)
usage_response.raise_for_status()
pprint(usage_response.json())

print("\nPhase 1 test completed successfully.")