import hmac

from fastapi import HTTPException, Request
from sqlalchemy.orm import Session

from app.beacon import write_beacon_event
from app.config import settings


def get_rapidapi_context(request: Request) -> dict[str, str | None]:
    return {
        "rapidapi_user": request.headers.get("X-RapidAPI-User"),
        "rapidapi_host": request.headers.get("X-RapidAPI-Host"),
        "rapidapi_proxy_secret_present": "yes"
        if request.headers.get("X-RapidAPI-Proxy-Secret")
        else "no",
    }


def verify_rapidapi_proxy_request(
    db: Session,
    request: Request,
    body_bytes: bytes | None = None,
) -> dict[str, str | None]:
    """
    Validates that a request reached IIOEN through RapidAPI Runtime.

    In local development, this can be switched on/off with:
    RAPIDAPI_REQUIRE_PROXY_SECRET=true/false

    In production RapidAPI launch mode, this should be true.
    """

    context = get_rapidapi_context(request)

    if not settings.rapidapi_require_proxy_secret:
        return context

    configured_secret = settings.rapidapi_proxy_secret.strip()

    if not configured_secret:
        write_beacon_event(
            db=db,
            request=request,
            event_type="rapidapi_proxy_secret_not_configured",
            severity="critical",
            risk_score=95,
            reason="RapidAPI proxy-secret validation is enabled, but RAPIDAPI_PROXY_SECRET is empty.",
            body_bytes=body_bytes,
        )
        raise HTTPException(
            status_code=500,
            detail="RapidAPI proxy-secret validation is enabled but not configured.",
        )

    provided_secret = request.headers.get("X-RapidAPI-Proxy-Secret")

    if not provided_secret:
        write_beacon_event(
            db=db,
            request=request,
            event_type="missing_rapidapi_proxy_secret",
            severity="high",
            risk_score=85,
            reason="Request missing X-RapidAPI-Proxy-Secret header.",
            body_bytes=body_bytes,
        )
        raise HTTPException(
            status_code=403,
            detail="Missing RapidAPI proxy secret.",
        )

    if not hmac.compare_digest(provided_secret, configured_secret):
        write_beacon_event(
            db=db,
            request=request,
            event_type="invalid_rapidapi_proxy_secret",
            severity="critical",
            risk_score=95,
            reason="Request used an invalid X-RapidAPI-Proxy-Secret header.",
            body_bytes=body_bytes,
        )
        raise HTTPException(
            status_code=403,
            detail="Invalid RapidAPI proxy secret.",
        )

    return context
