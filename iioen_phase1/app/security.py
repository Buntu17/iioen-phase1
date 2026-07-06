import hashlib
import hmac
import secrets
import time

import redis
from fastapi import HTTPException, Request
from sqlalchemy.orm import Session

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
        raise HTTPException(status_code=401, detail="Missing X-IIOEN-API-Key")

    tenant = get_tenant_from_api_key(db, api_key)

    if not tenant:
        raise HTTPException(status_code=401, detail="Invalid API key")

    if not tenant.is_active:
        raise HTTPException(status_code=403, detail="Tenant is disabled")

    if tenant.requests_used >= tenant.monthly_request_limit:
        raise HTTPException(status_code=429, detail="Monthly request limit exceeded")

    if not timestamp:
        raise HTTPException(status_code=400, detail="Missing X-IIOEN-Timestamp")

    if not nonce:
        raise HTTPException(status_code=400, detail="Missing X-IIOEN-Nonce")

    if not signature:
        raise HTTPException(status_code=401, detail="Missing X-IIOEN-Signature")

    try:
        ts = int(timestamp)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid timestamp")

    now = int(time.time())

    if abs(now - ts) > settings.request_time_drift_seconds:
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
        raise HTTPException(status_code=401, detail="Invalid request signature")

    nonce_key = f"iioen:nonce:{tenant.id}:{nonce}"

    was_set = redis_client.set(
        nonce_key,
        "used",
        nx=True,
        ex=settings.nonce_ttl_seconds,
    )

    if not was_set:
        raise HTTPException(status_code=401, detail="Replay attack detected")

    return tenant


def check_rate_limit(tenant: Tenant):
    minute_bucket = int(time.time() // 60)
    key = f"iioen:rate:{tenant.id}:{minute_bucket}"

    current = redis_client.incr(key)

    if current == 1:
        redis_client.expire(key, 70)

    if current > settings.rate_limit_per_minute:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
