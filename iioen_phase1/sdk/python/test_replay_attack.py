import hashlib
import hmac
import json
import os
import secrets
import time

import requests


BASE_URL = os.getenv("IIOEN_BASE_URL", "http://127.0.0.1:8000")
API_KEY = os.getenv("IIOEN_API_KEY")
SIGNING_SECRET = os.getenv("IIOEN_SIGNING_SECRET")


if not API_KEY or not SIGNING_SECRET:
    raise SystemExit(
        "Missing IIOEN_API_KEY or IIOEN_SIGNING_SECRET. "
        "Export them in the terminal before running this script."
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


path = "/v1/encrypt"
method = "POST"

payload = {
    "data": {
        "message": "This request will be replay-tested.",
        "test": "replay_attack",
    },
    "aad": {
        "purpose": "replay-test",
        "app": "iioen-python-sdk",
    },
}

raw = body_bytes(payload)

timestamp = str(int(time.time()))
nonce = secrets.token_hex(16)
signature = sign_request(method, path, raw, timestamp, nonce)

headers = {
    "Content-Type": "application/json",
    "X-IIOEN-API-Key": API_KEY,
    "X-IIOEN-Timestamp": timestamp,
    "X-IIOEN-Nonce": nonce,
    "X-IIOEN-Signature": signature,
}

print("Sending original signed request...")
first = requests.post(f"{BASE_URL}{path}", data=raw, headers=headers, timeout=30)
print("First response:", first.status_code, first.text)

print("\nReplaying exact same request...")
second = requests.post(f"{BASE_URL}{path}", data=raw, headers=headers, timeout=30)
print("Replay response:", second.status_code, second.text)

print("\nExpected result:")
print("First request should succeed.")
print("Second request should be blocked with replay attack detection.")
