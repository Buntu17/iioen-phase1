from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.audit import write_audit
from app.billing import ensure_billing_period
from app.crypto_agility import (
    decrypt_with_registry,
    encrypt_with_registry,
    get_active_key,
    get_key_by_kid,
)
from app.database import get_db
from app.rapidapi_gateway import verify_rapidapi_proxy_request
from app.rapidapi_tenants import (
    enforce_rapidapi_tenant_access,
    resolve_rapidapi_tenant,
)
from app.redaction import redact_payload
from app.product_info import (
    get_endpoint_reference,
    get_example_payloads,
    get_launch_checklist,
    get_product_info,
)
from app.schemas import (
    DecryptRequest,
    DecryptResponse,
    EncryptRequest,
    EncryptResponse,
    RedactRequest,
    RedactResponse,
    UsageResponse,
    VerifyRequest,
    VerifyResponse,
)
from app.segmentation import (
    build_segment_aad,
    segment_response_metadata,
    validate_segment_operation,
)


router = APIRouter(prefix="/rapidapi", tags=["rapidapi-launch"])


def count_usage(db: Session, tenant):
    tenant.requests_used += 1
    db.commit()


def datetime_to_text(value):
    if not value:
        return None

    return value.isoformat()


async def get_rapidapi_tenant_context(
    request: Request,
    db: Session,
):
    body_bytes = await request.body()

    rapidapi_context = verify_rapidapi_proxy_request(
        db=db,
        request=request,
        body_bytes=body_bytes,
    )

    tenant = resolve_rapidapi_tenant(
        db=db,
        request=request,
        rapidapi_context=rapidapi_context,
        body_bytes=body_bytes,
    )

    tenant = enforce_rapidapi_tenant_access(
        db=db,
        request=request,
        tenant=tenant,
        body_bytes=body_bytes,
    )

    return tenant, rapidapi_context



@router.get("/public/listing")
async def rapidapi_public_listing():
    return get_product_info()


@router.get("/public/endpoints")
async def rapidapi_public_endpoints():
    return get_endpoint_reference()


@router.get("/public/examples")
async def rapidapi_public_examples():
    return get_example_payloads()


@router.get("/public/launch-checklist")
async def rapidapi_public_launch_checklist():
    return get_launch_checklist()


@router.get("/health")
async def rapidapi_health(
    request: Request,
    db: Session = Depends(get_db),
):
    context = verify_rapidapi_proxy_request(
        db=db,
        request=request,
        body_bytes=b"",
    )

    return {
        "status": "rapidapi_gateway_ready",
        "service": "iioen-api",
        "launch_mode": "RapidAPI-first",
        "message": "RapidAPI proxy-secret validation passed.",
        "rapidapi_context": context,
    }


@router.post("/v1/encrypt", response_model=EncryptResponse)
async def rapidapi_encrypt(
    payload: EncryptRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    tenant, rapidapi_context = await get_rapidapi_tenant_context(request, db)

    validate_segment_operation(payload.segment, "encrypt")

    key_version = get_active_key(db, tenant)

    segmented_aad = build_segment_aad(
        aad=payload.aad,
        segment=payload.segment,
        environment=payload.environment,
    )

    envelope = encrypt_with_registry(
        data=payload.data,
        key_version=key_version,
        aad=segmented_aad,
    )

    envelope.update(
        segment_response_metadata(
            segment=payload.segment,
            environment=payload.environment,
        )
    )

    redacted_preview = None

    if payload.redact_preview:
        redacted_preview = redact_payload(payload.data)

    count_usage(db, tenant)

    write_audit(
        db,
        tenant.id,
        "rapidapi_encrypt",
        "success",
        f"segment={payload.segment}; rapidapi_user={rapidapi_context.get('rapidapi_user')}",
    )

    return EncryptResponse(
        envelope=envelope,
        redacted_preview=redacted_preview,
    )


@router.post("/v1/decrypt", response_model=DecryptResponse)
async def rapidapi_decrypt(
    payload: DecryptRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    tenant, rapidapi_context = await get_rapidapi_tenant_context(request, db)

    segment = payload.segment or payload.envelope.get("segment") or "general"
    environment = payload.environment or payload.envelope.get("environment") or "default"

    validate_segment_operation(segment, "decrypt")

    kid = payload.envelope.get("kid")
    key_version = get_key_by_kid(db, tenant, kid)

    segmented_aad = build_segment_aad(
        aad=payload.aad,
        segment=segment,
        environment=environment,
    )

    data = decrypt_with_registry(
        envelope=payload.envelope,
        key_version=key_version,
        aad=segmented_aad,
    )

    count_usage(db, tenant)

    write_audit(
        db,
        tenant.id,
        "rapidapi_decrypt",
        "success",
        f"segment={segment}; rapidapi_user={rapidapi_context.get('rapidapi_user')}",
    )

    return DecryptResponse(data=data)


@router.post("/v1/verify", response_model=VerifyResponse)
async def rapidapi_verify(
    payload: VerifyRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    tenant, rapidapi_context = await get_rapidapi_tenant_context(request, db)

    envelope = payload.envelope

    required_fields = [
        "iioen",
        "alg",
        "kid",
        "nonce",
        "ciphertext",
        "aad_sha256",
        "created_at",
    ]

    valid_shape = all(field in envelope for field in required_fields)

    count_usage(db, tenant)

    write_audit(
        db,
        tenant.id,
        "rapidapi_verify",
        "success" if valid_shape else "failed",
        f"rapidapi_user={rapidapi_context.get('rapidapi_user')}",
    )

    return VerifyResponse(
        valid_shape=valid_shape,
        alg=envelope.get("alg"),
        kid=envelope.get("kid"),
        segment=envelope.get("segment"),
        segment_policy=envelope.get("segment_policy"),
    )


@router.post("/v1/redact", response_model=RedactResponse)
async def rapidapi_redact(
    payload: RedactRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    tenant, rapidapi_context = await get_rapidapi_tenant_context(request, db)

    result = redact_payload(payload.data)

    count_usage(db, tenant)

    write_audit(
        db,
        tenant.id,
        "rapidapi_redact",
        "success",
        f"rapidapi_user={rapidapi_context.get('rapidapi_user')}",
    )

    return RedactResponse(**result)


@router.get("/v1/usage", response_model=UsageResponse)
async def rapidapi_usage(
    request: Request,
    db: Session = Depends(get_db),
):
    tenant, rapidapi_context = await get_rapidapi_tenant_context(request, db)
    tenant = ensure_billing_period(db, tenant)

    write_audit(
        db,
        tenant.id,
        "rapidapi_usage",
        "success",
        f"rapidapi_user={rapidapi_context.get('rapidapi_user')}",
    )

    return UsageResponse(
        tenant_id=tenant.id,
        company_name=tenant.company_name,
        plan_name=tenant.plan_name,
        subscription_status=tenant.subscription_status,
        requests_used=tenant.requests_used,
        monthly_request_limit=tenant.monthly_request_limit,
        requests_remaining=max(tenant.monthly_request_limit - tenant.requests_used, 0),
        rate_limit_per_minute=tenant.rate_limit_per_minute,
        billing_period_start=datetime_to_text(tenant.billing_period_start),
        billing_period_end=datetime_to_text(tenant.billing_period_end),
    )
