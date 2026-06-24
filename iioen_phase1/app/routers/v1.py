from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app.audit import write_audit
from app.crypto import (
    decrypt_payload,
    encrypt_payload,
    get_active_key,
    get_key_by_kid,
    verify_envelope_shape,
)
from app.database import get_db
from app.schemas import (
    DecryptRequest,
    DecryptResponse,
    EncryptRequest,
    EncryptResponse,
    UsageResponse,
    VerifyRequest,
    VerifyResponse,
)
from app.security import require_tenant

router = APIRouter(prefix="/v1", tags=["iioen-api"])


def increment_usage(db: Session, tenant):
    tenant.requests_used += 1
    db.commit()
    
    
@router.post("/encrypt", response_model=EncryptResponse)
def encrypt_endpoint(
    payload: EncryptRequest,
    x_iioen_api_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    tenant = require_tenant(db, x_iioen_api_key)
    key = get_active_key(db, tenant)
    
    envelope = encrypt_payload(
        data=payload.data,
        key=key,
        aad=payload.aad,
    )
    
    increment_usage(db, tenant)
    write_audit(db, tenant.id, "encrypt", "success")
 
    return EncryptResponse(envelope=envelope)


@router.post("/decrypt", response_model=DecryptResponse)
def decrypt_endpoint(
    payload: DecryptRequest,
    x_iioen_api_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    tenant = require_tenant(db, x_iioen_api_key)
    key = get_key_by_kid(db, tenant, payload.envelope.get("kid"))
 
    data = decrypt_payload(
        envelope=payload.envelope,
        key=key,
        aad=payload.aad,
    )
    
    increment_usage(db, tenant)
    write_audit(db, tenant.id, "decrypt", "success")
    
    return DecryptResponse(data=data)


@router.post("/verify", response_model=VerifyResponse)
def verify_endpoint(
    payload: VerifyRequest,
    x_iioen_api_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    tenant = require_tenant(db, x_iioen_api_key)
    
    valid, alg, kid = verify_envelope_shape(payload.envelope)
    
    increment_usage(db, tenant)
    write_audit(db, tenant.id, "verify", "success" if valid else "failed")
    
    return VerifyResponse(valid_shape=valid, alg=alg, kid=kid)


@router.get("/usage", response_model=UsageResponse)
def usage_endpoint(
    x_iioen_api_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    tenant = require_tenant(db, x_iioen_api_key)
    
    return UsageResponse(
        tenant_id=tenant.id,
        company_name=tenant.company_name,
        plan_name=tenant.plan_name,
        requests_used=tenant.requests_used,
        monthly_request_limit=tenant.monthly_request_limit,
        requests_remaining=max(tenant.monthly_request_limit - tenant.requests_used, 0),
    )