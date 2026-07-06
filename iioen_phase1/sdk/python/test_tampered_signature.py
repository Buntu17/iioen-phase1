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

original_payload = {
    "data": {
        "message": "Original message",
        "test": "tampered_signature",
    },
    "aad": {
        "purpose": "tamper-test",
        "app": "iioen-python-sdk",
    },
}

tampered_payload = {
    "data": {
        "message": "Tampered message",
        "test": "tampered_signature",
    },
    "aad": {
        "purpose": "tamper-test",
        "app": "iioen-python-sdk",
    },
}

original_raw = body_bytes(original_payload)
tampered_raw = body_bytes(tampered_payload)

timestamp = str(int(time.time()))
nonce = secrets.token_hex(16)

# Signature is created for the original body.
signature = sign_request(method, path, original_raw, timestamp, nonce)

headers = {
    "Content-Type": "application/json",
    "X-IIOEN-API-Key": API_KEY,
    "X-IIOEN-Timestamp": timestamp,
    "X-IIOEN-Nonce": nonce,
    "X-IIOEN-Signature": signature,
}

print("Sending tampered request with signature from original request...")
response = requests.post(f"{BASE_URL}{path}", data=tampered_raw, headers=headers, timeout=30)

print("Tampered response:", response.status_code, response.text)

print("\nExpected result:")
print("Request should be blocked with invalid request signature.")
