from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.audit import write_audit
from app.crypto import create_data_key
from app.database import get_db
from app.models import Tenant
from app.schemas import TenantCreate, TenantCreateResponse, TenantPublic, UsageResponse
from app.security import generate_api_key, hash_api_key, verify_admin_token


router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/tenants", response_model=TenantCreateResponse)
def create_tenant(
    payload: TenantCreate,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    verify_admin_token(authorization)
    
    raw_api_key = generate_api_key()
    
    tenant = Tenant(
        company_name=payload.company_name,
        api_key_hash=hash_api_key(raw_api_key),
        plan_name=payload.plan_name,
        monthly_request_limit=payload.monthly_request_limit,
    )
    
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    
    create_data_key(db, tenant)
    write_audit(db, tenant.id, "tenant_created", "success")
    
    return TenantCreateResponse(
        tenant_id=tenant.id,
        company_name=tenant.company_name,
        api_key=raw_api_key,
        plan_name=tenant.plan_name,
        monthly_request_limit=tenant.monthly_request_limit,
        important="Save this API key now. In production, show it only once.",
    )

@router.get("/tenants", response_model=list[TenantPublic])
def list_tenants(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    verify_admin_token(authorization)
    
    tenants = db.query(Tenant).order_by(Tenant.created_at.desc()).all()
    
    return [
        TenantPublic(
            tenant_id=t.id,
            company_name=t.company_name,
            plan_name=t.plan_name,
            monthly_request_limit=t.monthly_request_limit,
            requests_used=t.requests_used,
            is_active=t.is_active,
        )
        for t in tenants
    ]
    
    
@router.get("/tenants/{tenant_id}/usage", response_model=UsageResponse)
def tenant_usage(
    tenant_id: int,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    verify_admin_token(authorization)
    
    tenant = db.get(Tenant, tenant_id)
    
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    return UsageResponse(
        tenant_id=tenant.id,
        company_name=tenant.company_name,
        plan_name=tenant.plan_name,
        requests_used=tenant.requests_used,
        monthly_request_limit=tenant.monthly_request_limit,
        requests_remaining=max(tenant.monthly_request_limit - tenant.requests_used, 0),
    )
    
@router.patch("/tenants/{tenant_id}/disable")
def disable_tenant(
    tenant_id: int,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    verify_admin_token(authorization)
    
    tenant = db.get(Tenant, tenant_id)
    
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    tenant.is_active = False
    db.commit()
    write_audit(db, tenant.id, "tenant_disabled", "success")
    
    return {"message": "Tenant disabled", "tenant_id": tenant.id}


@router.patch("/tenants/{tenant_id}/enable")
def enable_tenant(
    tenant_id: int,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    verify_admin_token(authorization)
    
    tenant = db.get(Tenant, tenant_id)
    
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
 
    tenant.is_active = True
    db.commit()
    write_audit(db, tenant.id, "tenant_enabled", "success")
 
    return {"message": "Tenant enabled", "tenant_id": tenant.id}


@router.post("/tenants/{tenant_id}/rotate-data-key")
def rotate_data_key(
    tenant_id: int,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    verify_admin_token(authorization)
    
    tenant = db.get(Tenant, tenant_id)
    
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    key = create_data_key(db, tenant)
    write_audit(db, tenant.id, "data_key_rotated", "success", key.kid)
    
    return {
        "message": "New active data key created",
        "tenant_id": tenant.id,
        "kid": key.kid,
        "algorithm": key.algorithm,
    }
 