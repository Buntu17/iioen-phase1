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
from app.redaction import redact_payload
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
from app.security import check_rate_limit, verify_signed_request
from app.segmentation import (
    build_segment_aad,
    segment_response_metadata,
    validate_segment_operation,
)


router = APIRouter(prefix="/v1", tags=["iioen-api"])


async def get_verified_tenant(request: Request, db: Session):
    body_bytes = await request.body()
    tenant = verify_signed_request(db, request, body_bytes)
    check_rate_limit(tenant)
    return tenant


def count_usage(db: Session, tenant):
    tenant.requests_used += 1
    db.commit()


def datetime_to_text(value):
    if not value:
        return None

    return value.isoformat()


@router.post("/encrypt", response_model=EncryptResponse)
async def encrypt_endpoint(
    payload: EncryptRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    tenant = await get_verified_tenant(request, db)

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
    write_audit(db, tenant.id, "encrypt", "success", f"segment={payload.segment}")

    return EncryptResponse(
        envelope=envelope,
        redacted_preview=redacted_preview,
    )


@router.post("/decrypt", response_model=DecryptResponse)
async def decrypt_endpoint(
    payload: DecryptRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    tenant = await get_verified_tenant(request, db)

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
    write_audit(db, tenant.id, "decrypt", "success", f"segment={segment}")

    return DecryptResponse(data=data)


@router.post("/verify", response_model=VerifyResponse)
async def verify_endpoint(
    payload: VerifyRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    tenant = await get_verified_tenant(request, db)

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
    write_audit(db, tenant.id, "verify", "success" if valid_shape else "failed")

    return VerifyResponse(
        valid_shape=valid_shape,
        alg=envelope.get("alg"),
        kid=envelope.get("kid"),
        segment=envelope.get("segment"),
        segment_policy=envelope.get("segment_policy"),
    )


@router.post("/redact", response_model=RedactResponse)
async def redact_endpoint(
    payload: RedactRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    tenant = await get_verified_tenant(request, db)

    result = redact_payload(payload.data)

    count_usage(db, tenant)
    write_audit(db, tenant.id, "redact", "success")

    return RedactResponse(**result)


@router.get("/usage", response_model=UsageResponse)
async def usage_endpoint(
    request: Request,
    db: Session = Depends(get_db),
):
    tenant = await get_verified_tenant(request, db)
    tenant = ensure_billing_period(db, tenant)

    write_audit(db, tenant.id, "usage", "success")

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
