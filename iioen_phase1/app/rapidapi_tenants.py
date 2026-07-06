from fastapi import HTTPException, Request
from sqlalchemy.orm import Session

from app.audit import write_audit
from app.beacon import write_beacon_event
from app.billing import apply_plan_to_tenant, ensure_billing_period, tenant_can_use_api
from app.crypto_agility import create_key_version
from app.models import Tenant
from app.security import (
    check_rate_limit,
    generate_api_key,
    generate_signing_secret,
    hash_api_key,
)


def clean_rapidapi_user(value: str | None) -> str | None:
    if not value:
        return None

    clean = value.strip()

    if not clean:
        return None

    return clean


def resolve_rapidapi_tenant(
    db: Session,
    request: Request,
    rapidapi_context: dict,
    body_bytes: bytes | None = None,
) -> Tenant:
    rapidapi_user = clean_rapidapi_user(rapidapi_context.get("rapidapi_user"))

    if not rapidapi_user:
        write_beacon_event(
            db=db,
            request=request,
            event_type="missing_rapidapi_user",
            severity="high",
            risk_score=80,
            reason="RapidAPI request passed proxy validation but did not include X-RapidAPI-User.",
            body_bytes=body_bytes,
        )
        raise HTTPException(
            status_code=400,
            detail="Missing X-RapidAPI-User header.",
        )

    tenant = (
        db.query(Tenant)
        .filter(Tenant.rapidapi_user == rapidapi_user)
        .first()
    )

    if tenant:
        return tenant

    internal_api_key = generate_api_key()
    internal_signing_secret = generate_signing_secret()

    tenant = Tenant(
        company_name=f"RapidAPI User {rapidapi_user}",
        api_key_hash=hash_api_key(internal_api_key),
        signing_secret=internal_signing_secret,
        rapidapi_user=rapidapi_user,
        rapidapi_subscription=request.headers.get("X-RapidAPI-Subscription"),
        rapidapi_plan=request.headers.get("X-RapidAPI-Plan"),
    )

    # RapidAPI is the marketplace layer. Internally we start users on Free
    # unless we manually upgrade them through /admin/tenants/{id}/plan.
    apply_plan_to_tenant(
        tenant=tenant,
        plan_name="free",
        subscription_status="active",
    )

    db.add(tenant)
    db.commit()
    db.refresh(tenant)

    create_key_version(db, tenant)

    write_audit(
        db,
        tenant.id,
        "rapidapi_tenant_created",
        "success",
        f"rapidapi_user={rapidapi_user}; plan={tenant.plan_name}",
    )

    return tenant


def enforce_rapidapi_tenant_access(
    db: Session,
    request: Request,
    tenant: Tenant,
    body_bytes: bytes | None = None,
) -> Tenant:
    tenant = ensure_billing_period(db, tenant)

    if not tenant.is_active:
        write_beacon_event(
            db=db,
            request=request,
            tenant_id=tenant.id,
            event_type="rapidapi_disabled_tenant_access",
            severity="high",
            risk_score=80,
            reason="Disabled RapidAPI tenant attempted to access protected endpoint.",
            body_bytes=body_bytes,
        )
        raise HTTPException(status_code=403, detail="Tenant is disabled.")

    if not tenant_can_use_api(tenant):
        write_beacon_event(
            db=db,
            request=request,
            tenant_id=tenant.id,
            event_type="rapidapi_subscription_blocked",
            severity="high",
            risk_score=80,
            reason=f"RapidAPI tenant subscription status is '{tenant.subscription_status}'.",
            body_bytes=body_bytes,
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
            event_type="rapidapi_quota_exceeded",
            severity="medium",
            risk_score=40,
            reason="RapidAPI tenant exceeded monthly request limit.",
            body_bytes=body_bytes,
        )
        raise HTTPException(status_code=429, detail="Monthly request limit exceeded.")

    check_rate_limit(tenant)

    return tenant
