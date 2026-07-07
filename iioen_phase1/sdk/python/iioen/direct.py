from typing import Any

import requests

from .errors import IIOENAPIError, IIOENConfigError
from .signing import compact_json_bytes, signed_headers


class IIOENDirectClient:
    """
    Direct signed IIOEN client.

    This is for the future solo/direct IIOEN platform. It calls /v1 endpoints
    and signs every request with the IIOEN HMAC contract.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        signing_secret: str,
        timeout_seconds: int = 30,
    ):
        if not base_url:
            raise IIOENConfigError("base_url is required")

        if not api_key:
            raise IIOENConfigError("api_key is required")

        if not signing_secret:
            raise IIOENConfigError("signing_secret is required")

        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.signing_secret = signing_secret
        self.timeout_seconds = timeout_seconds

    def _request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        body = body or {}
        body_bytes = compact_json_bytes(body)

        headers = signed_headers(
            api_key=self.api_key,
            signing_secret=self.signing_secret,
            method=method,
            path=path,
            body_bytes=body_bytes,
        )

        response = requests.request(
            method=method.upper(),
            url=f"{self.base_url}{path}",
            data=body_bytes,
            headers=headers,
            timeout=self.timeout_seconds,
        )

        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", response.text)
            except Exception:
                detail = response.text

            raise IIOENAPIError(
                status_code=response.status_code,
                message=str(detail),
                response_text=response.text,
            )

        if not response.text:
            return {}

        return response.json()

    def encrypt(
        self,
        data: Any,
        aad: dict[str, Any] | None = None,
        redact_preview: bool = False,
        segment: str = "general",
        environment: str = "default",
    ) -> dict[str, Any]:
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
    ) -> dict[str, Any]:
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

    def verify(self, envelope: dict[str, Any]) -> dict[str, Any]:
        return self._request(
            "POST",
            "/v1/verify",
            {
                "envelope": envelope,
            },
        )

    def redact(self, data: Any) -> dict[str, Any]:
        return self._request(
            "POST",
            "/v1/redact",
            {
                "data": data,
            },
        )

    def usage(self) -> dict[str, Any]:
        return self._request("GET", "/v1/usage", {})
