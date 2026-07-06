from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.orm import Session

from app.audit import write_audit
from app.beacon import beacon_public_view
from app.billing import apply_plan_to_tenant
from app.crypto_agility import create_key_version
from app.database import get_db
from app.models import BeaconEvent, Tenant
from app.plans import PLAN_REGISTRY
from app.schemas import (
    BeaconEventsResponse,
    PlansResponse,
    TenantCreate,
    TenantCreateResponse,
    TenantPlanUpdate,
    TenantPublic,
)
from app.security import (
    generate_api_key,
    generate_signing_secret,
    hash_api_key,
    verify_admin_token,
)


router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/plans", response_model=PlansResponse)
def list_plans(
    authorization: str | None = Header(default=None),
):
    verify_admin_token(authorization)

    return {
        "plans": PLAN_REGISTRY,
    }


@router.post("/tenants", response_model=TenantCreateResponse)
def create_tenant(
    payload: TenantCreate,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    verify_admin_token(authorization)

    api_key = generate_api_key()
    signing_secret = generate_signing_secret()

    tenant = Tenant(
        company_name=payload.company_name,
        api_key_hash=hash_api_key(api_key),
        signing_secret=signing_secret,
    )

    apply_plan_to_tenant(
        tenant=tenant,
        plan_name=payload.plan_name,
        subscription_status=payload.subscription_status,
    )

    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    create_key_version(db, tenant)
    write_audit(
        db,
        tenant.id,
        "tenant_created",
        "success",
        f"plan={tenant.plan_name}; status={tenant.subscription_status}",
    )

    return {
        "tenant_id": tenant.id,
        "company_name": tenant.company_name,
        "api_key": api_key,
        "signing_secret": signing_secret,
        "plan_name": tenant.plan_name,
        "subscription_status": tenant.subscription_status,
        "monthly_request_limit": tenant.monthly_request_limit,
        "rate_limit_per_minute": tenant.rate_limit_per_minute,
        "important": "Save api_key and signing_secret now. In production, show these only once.",
    }


@router.get("/tenants", response_model=list[TenantPublic])
def list_tenants(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    verify_admin_token(authorization)

    tenants = db.query(Tenant).order_by(Tenant.created_at.desc()).all()

    return [
        {
            "tenant_id": t.id,
            "company_name": t.company_name,
            "plan_name": t.plan_name,
            "subscription_status": t.subscription_status,
            "monthly_request_limit": t.monthly_request_limit,
            "rate_limit_per_minute": t.rate_limit_per_minute,
            "requests_used": t.requests_used,
            "is_active": t.is_active,
        }
        for t in tenants
    ]


@router.patch("/tenants/{tenant_id}/plan", response_model=TenantPublic)
def update_tenant_plan(
    tenant_id: int,
    payload: TenantPlanUpdate,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    verify_admin_token(authorization)

    tenant = db.get(Tenant, tenant_id)

    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    apply_plan_to_tenant(
        tenant=tenant,
        plan_name=payload.plan_name,
        subscription_status=payload.subscription_status,
    )

    db.commit()
    db.refresh(tenant)

    write_audit(
        db,
        tenant.id,
        "tenant_plan_updated",
        "success",
        f"plan={tenant.plan_name}; status={tenant.subscription_status}",
    )

    return {
        "tenant_id": tenant.id,
        "company_name": tenant.company_name,
        "plan_name": tenant.plan_name,
        "subscription_status": tenant.subscription_status,
        "monthly_request_limit": tenant.monthly_request_limit,
        "rate_limit_per_minute": tenant.rate_limit_per_minute,
        "requests_used": tenant.requests_used,
        "is_active": tenant.is_active,
    }


@router.get("/beacon-events", response_model=BeaconEventsResponse)
def list_beacon_events(
    authorization: str | None = Header(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
):
    verify_admin_token(authorization)

    events = (
        db.query(BeaconEvent)
        .order_by(BeaconEvent.created_at.desc())
        .limit(limit)
        .all()
    )

    return {
        "events": [beacon_public_view(event) for event in events]
    }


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


@router.post("/tenants/{tenant_id}/rotate-key")
def rotate_tenant_key(
    tenant_id: int,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    verify_admin_token(authorization)

    tenant = db.get(Tenant, tenant_id)

    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    key_version = create_key_version(db, tenant)

    write_audit(db, tenant.id, "key_rotated", "success", key_version.kid)

    return {
        "message": "New key version created",
        "tenant_id": tenant.id,
        "kid": key_version.kid,
        "algorithm": key_version.algorithm,
    }
