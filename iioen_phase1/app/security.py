import hashlib
import hmac
import secrets

from fastapi import Header, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Tenant


def generate_api_key() -> str:
 return "iioen_live_" + secrets.token_urlsafe(32)


def hash_api_key(api_key: str) -> str:
    return hmac.new(
        settings.api_key_pepper.encode(),
        api_key.encode(),
        hashlib.sha256,
    ).hexdigest()


def verify_admin_token(authorization: str | None):
 if not authorization:
    raise HTTPException(status_code=401, detail="Missing Authorization header")
 if not authorization.startswith("Bearer "):
    raise HTTPException(
        status_code=401,
        detail="Use Authorization: Bearer YOUR_ADMIN_TOKEN",
     )

 token = authorization.replace("Bearer ", "", 1).strip()

 if not hmac.compare_digest(token, settings.admin_token):
    raise HTTPException(status_code=403, detail="Invalid admin token")


 return True

def get_tenant_by_api_key(db: Session, api_key: str) -> Tenant | None:
    api_key_hash = hash_api_key(api_key)
    return db.query(Tenant).filter(Tenant.api_key_hash == api_key_hash).first()


def require_tenant(
    db: Session,
    x_iioen_api_key: str | None,
) -> Tenant:
    if not x_iioen_api_key:
        raise HTTPException(status_code=401, detail="Missing X-IIOEN-API-Key header")
    
    tenant = get_tenant_by_api_key(db, x_iioen_api_key)
    
    if not tenant:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    
    if not tenant.is_active:
        raise HTTPException(status_code=403, detail="Tenant account is disabled")
    
    
    if tenant.requests_used >= tenant.monthly_request_limit:
        raise HTTPException(status_code=429, detail="Monthly request limit exceeded")
    
    return tenant
