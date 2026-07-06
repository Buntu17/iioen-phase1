import hashlib
import hmac
import secrets
import time

import redis
from fastapi import HTTPException, Request
from sqlalchemy.orm import Session

from app.beacon import write_beacon_event
from app.billing import ensure_billing_period, tenant_can_use_api
from app.config import settings
from app.models import Tenant


redis_client = redis.from_url(settings.redis_url, decode_responses=True)


def hash_api_key(api_key: str) -> str:
    return hmac.new(
        settings.api_key_pepper.encode(),
        api_key.encode(),
        hashlib.sha256,
    ).hexdigest()


def generate_api_key() -> str:
    return "iioen_live_" + secrets.token_urlsafe(32)


def generate_signing_secret() -> str:
    return secrets.token_urlsafe(48)


def get_tenant_from_api_key(db: Session, api_key: str) -> Tenant | None:
    api_key_hash = hash_api_key(api_key)
    return db.query(Tenant).filter(Tenant.api_key_hash == api_key_hash).first()


def verify_admin_token(authorization: str | None):
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing admin authorization header")

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Use Authorization: Bearer YOUR_ADMIN_TOKEN",
        )

    token = authorization.replace("Bearer ", "", 1).strip()

    if not hmac.compare_digest(token, settings.admin_token):
        raise HTTPException(status_code=403, detail="Invalid admin token")

    return True


def canonical_body_hash(body_bytes: bytes) -> str:
    return hashlib.sha256(body_bytes).hexdigest()


def build_signature_message(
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


def verify_signed_request(db: Session, request: Request, body_bytes: bytes) -> Tenant:
    api_key = request.headers.get("X-IIOEN-API-Key")
    timestamp = request.headers.get("X-IIOEN-Timestamp")
    nonce = request.headers.get("X-IIOEN-Nonce")
    signature = request.headers.get("X-IIOEN-Signature")

    if not api_key:
        write_beacon_event(
            db=db,
            request=request,
            event_type="missing_api_key",
            severity="medium",
            risk_score=45,
            reason="Request missing X-IIOEN-API-Key header.",
            body_bytes=body_bytes,
            nonce=nonce,
        )
        raise HTTPException(status_code=401, detail="Missing X-IIOEN-API-Key")

    tenant = get_tenant_from_api_key(db, api_key)

    if not tenant:
        write_beacon_event(
            db=db,
            request=request,
            event_type="invalid_api_key",
            severity="high",
            risk_score=75,
            reason="Request used an API key that does not match any tenant.",
            body_bytes=body_bytes,
            nonce=nonce,
        )
        raise HTTPException(status_code=401, detail="Invalid API key")

    ensure_billing_period(db, tenant)

    if not tenant.is_active:
        write_beacon_event(
            db=db,
            request=request,
            tenant_id=tenant.id,
            event_type="disabled_tenant_key_used",
            severity="high",
            risk_score=80,
            reason="Disabled tenant attempted to access protected endpoint.",
            body_bytes=body_bytes,
            nonce=nonce,
        )
        raise HTTPException(status_code=403, detail="Tenant is disabled")

    if not tenant_can_use_api(tenant):
        write_beacon_event(
            db=db,
            request=request,
            tenant_id=tenant.id,
            event_type="subscription_blocked",
            severity="high",
            risk_score=80,
            reason=f"Tenant subscription status is '{tenant.subscription_status}'.",
            body_bytes=body_bytes,
            nonce=nonce,
        )
        raise HTTPException(
            status_code=402,
            detail=f"Subscription status '{tenant.subscription_status}' is not allowed to use the API.",
        )

    if tenant.requests_used >= tenant.monthly_request_limit:
        write_beacon_event(
            db=db,
            request=request,
            tenant_id=tenant.id,
            event_type="quota_exceeded",
            severity="medium",
            risk_score=40,
            reason="Tenant exceeded monthly request limit.",
            body_bytes=body_bytes,
            nonce=nonce,
        )
        raise HTTPException(status_code=429, detail="Monthly request limit exceeded")

    if not timestamp:
        write_beacon_event(
            db=db,
            request=request,
            tenant_id=tenant.id,
            event_type="missing_timestamp",
            severity="medium",
            risk_score=45,
            reason="Signed request missing X-IIOEN-Timestamp.",
            body_bytes=body_bytes,
            nonce=nonce,
        )
        raise HTTPException(status_code=400, detail="Missing X-IIOEN-Timestamp")

    if not nonce:
        write_beacon_event(
            db=db,
            request=request,
            tenant_id=tenant.id,
            event_type="missing_nonce",
            severity="medium",
            risk_score=45,
            reason="Signed request missing X-IIOEN-Nonce.",
            body_bytes=body_bytes,
            nonce=nonce,
        )
        raise HTTPException(status_code=400, detail="Missing X-IIOEN-Nonce")

    if not signature:
        write_beacon_event(
            db=db,
            request=request,
            tenant_id=tenant.id,
            event_type="missing_signature",
            severity="high",
            risk_score=70,
            reason="Signed request missing X-IIOEN-Signature.",
            body_bytes=body_bytes,
            nonce=nonce,
        )
        raise HTTPException(status_code=401, detail="Missing X-IIOEN-Signature")

    try:
        ts = int(timestamp)
    except ValueError:
        write_beacon_event(
            db=db,
            request=request,
            tenant_id=tenant.id,
            event_type="invalid_timestamp",
            severity="medium",
            risk_score=50,
            reason="Signed request timestamp is not a valid integer.",
            body_bytes=body_bytes,
            nonce=nonce,
        )
        raise HTTPException(status_code=400, detail="Invalid timestamp")

    now = int(time.time())

    if abs(now - ts) > settings.request_time_drift_seconds:
        write_beacon_event(
            db=db,
            request=request,
            tenant_id=tenant.id,
            event_type="expired_request",
            severity="high",
            risk_score=70,
            reason="Signed request timestamp is outside allowed drift window.",
            body_bytes=body_bytes,
            nonce=nonce,
        )
        raise HTTPException(status_code=401, detail="Request expired")

    body_hash = canonical_body_hash(body_bytes)

    message = build_signature_message(
        request.method,
        request.url.path,
        timestamp,
        nonce,
        body_hash,
    )

    expected = hmac.new(
        tenant.signing_secret.encode(),
        message.encode(),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(expected, signature):
        write_beacon_event(
            db=db,
            request=request,
            tenant_id=tenant.id,
            event_type="invalid_request_signature",
            severity="critical",
            risk_score=90,
            reason="Request signature did not match expected HMAC signature.",
            body_bytes=body_bytes,
            nonce=nonce,
        )
        raise HTTPException(status_code=401, detail="Invalid request signature")

    nonce_key = f"iioen:nonce:{tenant.id}:{nonce}"

    was_set = redis_client.set(
        nonce_key,
        "used",
        nx=True,
        ex=settings.nonce_ttl_seconds,
    )

    if not was_set:
        write_beacon_event(
            db=db,
            request=request,
            tenant_id=tenant.id,
            event_type="replay_attack_detected",
            severity="critical",
            risk_score=95,
            reason="Nonce was reused inside the replay protection window.",
            body_bytes=body_bytes,
            nonce=nonce,
        )
        raise HTTPException(status_code=401, detail="Replay attack detected")

    return tenant


def check_rate_limit(tenant: Tenant):
    minute_bucket = int(time.time() // 60)
    key = f"iioen:rate:{tenant.id}:{minute_bucket}"

    current = redis_client.incr(key)

    if current == 1:
        redis_client.expire(key, 70)

    tenant_limit = tenant.rate_limit_per_minute or settings.rate_limit_per_minute

    if current > tenant_limit:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded for plan '{tenant.plan_name}'",
        )
