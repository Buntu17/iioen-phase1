import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

import requests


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


def load_tenant_secret(name: str) -> str | None:
    response_path = PROJECT_ROOT / "phase2_tenant_response.json"

    if not response_path.exists():
        return None

    data = json.loads(response_path.read_text())
    return data.get(name)


API_KEY = os.getenv("IIOEN_API_KEY") or load_tenant_secret("api_key")
SIGNING_SECRET = os.getenv("IIOEN_SIGNING_SECRET") or load_tenant_secret("signing_secret")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN") or load_env_value("ADMIN_TOKEN")


if not API_KEY or not SIGNING_SECRET:
    raise SystemExit(
        "Missing API key/signing secret. Export IIOEN_API_KEY and IIOEN_SIGNING_SECRET "
        "or make sure phase2_tenant_response.json exists."
    )

if not ADMIN_TOKEN:
    raise SystemExit(
        "Missing ADMIN_TOKEN. Export it or make sure .env exists."
    )


def body_bytes(body):
    return json.dumps(
        body,
        separators=(",", ":"),
        sort_keys=True,
        ensure_ascii=False,
    ).encode()


def sign_request(method, path, raw_body, timestamp, nonce):
    body_hash = hashlib.sha256(raw_body).hexdigest()

    message = "\n".join(
        [
            method.upper(),
            path,
            timestamp,
            nonce,
            body_hash,
        ]
    )

    return hmac.new(
        SIGNING_SECRET.encode(),
        message.encode(),
        hashlib.sha256,
    ).hexdigest()


def signed_headers(method, path, raw_body, nonce=None):
    timestamp = str(int(time.time()))
    nonce = nonce or secrets.token_hex(16)

    signature = sign_request(method, path, raw_body, timestamp, nonce)

    return {
        "Content-Type": "application/json",
        "X-IIOEN-API-Key": API_KEY,
        "X-IIOEN-Timestamp": timestamp,
        "X-IIOEN-Nonce": nonce,
        "X-IIOEN-Signature": signature,
    }


print("Beacon test 1: missing API key...")
missing_key_payload = {"data": {"message": "Missing API key should trigger Beacon."}}
response = requests.post(
    f"{BASE_URL}/v1/redact",
    json=missing_key_payload,
    timeout=30,
)
print("Missing API key response:", response.status_code, response.text)


print("\nBeacon test 2: invalid API key...")
invalid_headers = {
    "Content-Type": "application/json",
    "X-IIOEN-API-Key": "iioen_live_invalid_demo_key",
}
response = requests.post(
    f"{BASE_URL}/v1/redact",
    data=body_bytes({"data": {"message": "Invalid API key should trigger Beacon."}}),
    headers=invalid_headers,
    timeout=30,
)
print("Invalid API key response:", response.status_code, response.text)


print("\nBeacon test 3: invalid signature...")
path = "/v1/encrypt"
original_payload = {
    "data": {
        "message": "Original signed body",
        "test": "beacon_invalid_signature",
    },
    "aad": {
        "purpose": "beacon-test",
    },
}

tampered_payload = {
    "data": {
        "message": "Tampered body",
        "test": "beacon_invalid_signature",
    },
    "aad": {
        "purpose": "beacon-test",
    },
}

original_raw = body_bytes(original_payload)
tampered_raw = body_bytes(tampered_payload)

headers = signed_headers("POST", path, original_raw)

response = requests.post(
    f"{BASE_URL}{path}",
    data=tampered_raw,
    headers=headers,
    timeout=30,
)
print("Invalid signature response:", response.status_code, response.text)


print("\nBeacon test 4: replay attack...")
replay_payload = {
    "data": {
        "message": "Replay attack Beacon test",
        "test": "beacon_replay",
    },
    "aad": {
        "purpose": "beacon-test",
    },
}

replay_raw = body_bytes(replay_payload)
replay_headers = signed_headers("POST", path, replay_raw)

first = requests.post(
    f"{BASE_URL}{path}",
    data=replay_raw,
    headers=replay_headers,
    timeout=30,
)

second = requests.post(
    f"{BASE_URL}{path}",
    data=replay_raw,
    headers=replay_headers,
    timeout=30,
)

print("Replay first response:", first.status_code)
print("Replay second response:", second.status_code, second.text)


print("\nFetching latest Beacon events...")
events_response = requests.get(
    f"{BASE_URL}/admin/beacon-events?limit=10",
    headers={
        "Authorization": f"Bearer {ADMIN_TOKEN}",
    },
    timeout=30,
)

print("Beacon events response:", events_response.status_code)
print(events_response.text)


print("\nExpected:")
print("Missing API key should be logged.")
print("Invalid API key should be logged.")
print("Invalid signature should be logged.")
print("Replay attack should be logged.")
print("Beacon events should return recent defensive incident records.")
