from typing import Any

import requests

from .errors import IIOENAPIError, IIOENConfigError


class IIOENRapidAPIClient:
    """
    RapidAPI-first IIOEN client.

    Production RapidAPI users normally provide:
    - rapidapi_key
    - rapidapi_host

    Local development can also pass:
    - dev_proxy_secret
    - dev_user

    The local dev fields simulate RapidAPI provider-side headers while testing
    against http://127.0.0.1:8000 directly.
    """

    def __init__(
        self,
        base_url: str,
        rapidapi_key: str | None = None,
        rapidapi_host: str | None = None,
        timeout_seconds: int = 30,
        dev_proxy_secret: str | None = None,
        dev_user: str | None = None,
    ):
        if not base_url:
            raise IIOENConfigError("base_url is required")

        self.base_url = base_url.rstrip("/")
        self.rapidapi_key = rapidapi_key
        self.rapidapi_host = rapidapi_host
        self.timeout_seconds = timeout_seconds
        self.dev_proxy_secret = dev_proxy_secret
        self.dev_user = dev_user

    def _headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
        }

        if self.rapidapi_key:
            headers["X-RapidAPI-Key"] = self.rapidapi_key

        if self.rapidapi_host:
            headers["X-RapidAPI-Host"] = self.rapidapi_host

        # Local development only. In real RapidAPI production traffic,
        # RapidAPI itself injects the provider proxy-secret header.
        if self.dev_proxy_secret:
            headers["X-RapidAPI-Proxy-Secret"] = self.dev_proxy_secret

        # Local development only. In real RapidAPI traffic, RapidAPI supplies
        # the user identity header to the provider backend.
        if self.dev_user:
            headers["X-RapidAPI-User"] = self.dev_user

        return headers

    def _request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        response = requests.request(
            method=method.upper(),
            url=f"{self.base_url}{path}",
            json=body if body is not None else None,
            headers=self._headers(),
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
            "/rapidapi/v1/encrypt",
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
            "/rapidapi/v1/decrypt",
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
            "/rapidapi/v1/verify",
            {
                "envelope": envelope,
            },
        )

    def redact(self, data: Any) -> dict[str, Any]:
        return self._request(
            "POST",
            "/rapidapi/v1/redact",
            {
                "data": data,
            },
        )

    def usage(self) -> dict[str, Any]:
        return self._request("GET", "/rapidapi/v1/usage")
