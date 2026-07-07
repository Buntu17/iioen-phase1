import hashlib
import hmac
import json
import secrets
import time
from typing import Any


def compact_json_bytes(body: dict[str, Any]) -> bytes:
    return json.dumps(
        body,
        separators=(",", ":"),
        sort_keys=True,
        ensure_ascii=False,
    ).encode()


def body_sha256(body_bytes: bytes) -> str:
    return hashlib.sha256(body_bytes).hexdigest()


def create_nonce() -> str:
    return secrets.token_hex(16)


def create_timestamp() -> str:
    return str(int(time.time()))


def signing_message(
    method: str,
    path: str,
    timestamp: str,
    nonce: str,
    body_hash: str,
) -> str:
    return "\n".join(
        [
            method.upper(),
            path,
            timestamp,
            nonce,
            body_hash,
        ]
    )


def hmac_sha256(signing_secret: str, message: str) -> str:
    return hmac.new(
        signing_secret.encode(),
        message.encode(),
        hashlib.sha256,
    ).hexdigest()


def signed_headers(
    api_key: str,
    signing_secret: str,
    method: str,
    path: str,
    body_bytes: bytes,
) -> dict[str, str]:
    timestamp = create_timestamp()
    nonce = create_nonce()
    digest = body_sha256(body_bytes)

    message = signing_message(
        method=method,
        path=path,
        timestamp=timestamp,
        nonce=nonce,
        body_hash=digest,
    )

    signature = hmac_sha256(signing_secret, message)

    return {
        "Content-Type": "application/json",
        "X-IIOEN-API-Key": api_key,
        "X-IIOEN-Timestamp": timestamp,
        "X-IIOEN-Nonce": nonce,
        "X-IIOEN-Request-ID": f"req_{nonce}",
        "X-IIOEN-Signature": signature,
    }
