import hashlib
import hmac
import json
import secrets
import time
from typing import Any

import requests


class IIOENClient:
    def __init__(self, base_url: str, api_key: str, signing_secret: str):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.signing_secret = signing_secret

    def _body_bytes(self, body: dict[str, Any]) -> bytes:
        return json.dumps(
            body,
            separators=(",", ":"),
            sort_keys=True,
            ensure_ascii=False,
        ).encode()

    def _headers(self, method: str, path: str, body_bytes: bytes) -> dict[str, str]:
        timestamp = str(int(time.time()))
        nonce = secrets.token_hex(16)
        body_hash = hashlib.sha256(body_bytes).hexdigest()

        message = "\n".join(
            [
                method.upper(),
                path,
                timestamp,
                nonce,
                body_hash,
            ]
        )

        signature = hmac.new(
            self.signing_secret.encode(),
            message.encode(),
            hashlib.sha256,
        ).hexdigest()

        return {
            "Content-Type": "application/json",
            "X-IIOEN-API-Key": self.api_key,
            "X-IIOEN-Timestamp": timestamp,
            "X-IIOEN-Nonce": nonce,
            "X-IIOEN-Signature": signature,
        }

    def _request(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        body_bytes = self._body_bytes(body)
        headers = self._headers(method, path, body_bytes)

        response = requests.request(
            method=method.upper(),
            url=f"{self.base_url}{path}",
            data=body_bytes,
            headers=headers,
            timeout=30,
        )

        if not response.ok:
            raise RuntimeError(
                f"IIOEN request failed: {response.status_code} {response.text}"
            )

        return response.json()

    def encrypt(
        self,
        data: Any,
        aad: dict[str, Any] | None = None,
        redact_preview: bool = False,
        segment: str = "general",
        environment: str = "default",
    ):
        return self._request(
            "POST",
            "/v1/encrypt",
            {
                "data": data,
                "aad": aad,
                "redact_preview": redact_preview,
                "segment": segment,
                "environment": environment,
            },
        )

    def decrypt(
        self,
        envelope: dict[str, Any],
        aad: dict[str, Any] | None = None,
        segment: str | None = None,
        environment: str | None = None,
    ):
        return self._request(
            "POST",
            "/v1/decrypt",
            {
                "envelope": envelope,
                "aad": aad,
                "segment": segment,
                "environment": environment,
            },
        )

    def verify(self, envelope: dict[str, Any]):
        return self._request(
            "POST",
            "/v1/verify",
            {
                "envelope": envelope,
            },
        )

    def redact(self, data: Any):
        return self._request(
            "POST",
            "/v1/redact",
            {
                "data": data,
            },
        )

    def usage(self):
        return self._request("GET", "/v1/usage", {})
