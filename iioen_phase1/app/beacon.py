import hashlib
import secrets
from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from app.models import BeaconEvent


def get_source_ip(request: Request) -> str | None:
    if request.client:
        return request.client.host
    return None


def get_forwarded_for(request: Request) -> str | None:
    return request.headers.get("X-Forwarded-For")


def get_user_agent(request: Request) -> str | None:
    return request.headers.get("User-Agent")


def body_sha256(body_bytes: bytes | None) -> str | None:
    if body_bytes is None:
        return None

    return hashlib.sha256(body_bytes).hexdigest()


def create_request_id() -> str:
    return "beacon_" + secrets.token_hex(16)


def write_beacon_event(
    db: Session,
    request: Request,
    event_type: str,
    severity: str,
    risk_score: int,
    reason: str,
    tenant_id: int | None = None,
    body_bytes: bytes | None = None,
    nonce: str | None = None,
) -> BeaconEvent:
    event = BeaconEvent(
        tenant_id=tenant_id,
        event_type=event_type,
        severity=severity,
        risk_score=risk_score,
        reason=reason,
        request_id=create_request_id(),
        method=request.method,
        path=request.url.path,
        source_ip=get_source_ip(request),
        forwarded_for=get_forwarded_for(request),
        user_agent=get_user_agent(request),
        nonce=nonce,
        body_sha256=body_sha256(body_bytes),
    )

    db.add(event)
    db.commit()
    db.refresh(event)

    return event


def beacon_public_view(event: BeaconEvent) -> dict[str, Any]:
    return {
        "id": event.id,
        "tenant_id": event.tenant_id,
        "event_type": event.event_type,
        "severity": event.severity,
        "risk_score": event.risk_score,
        "reason": event.reason,
        "request_id": event.request_id,
        "method": event.method,
        "path": event.path,
        "source_ip": event.source_ip,
        "forwarded_for": event.forwarded_for,
        "user_agent": event.user_agent,
        "nonce": event.nonce,
        "body_sha256": event.body_sha256,
        "created_at": event.created_at.isoformat() if event.created_at else None,
    }
