from typing import Any

from fastapi import HTTPException


SEGMENT_POLICIES = {
    "general": {
        "policy": "IIOEN_SEGMENT_GENERAL_V1",
        "description": "Default segment for normal protected data.",
        "allowed_operations": ["encrypt", "decrypt", "verify", "redact"],
    },
    "payments": {
        "policy": "IIOEN_SEGMENT_PAYMENTS_V1",
        "description": "Payment, billing, card, invoice, and checkout data.",
        "allowed_operations": ["encrypt", "decrypt", "verify", "redact"],
    },
    "identity": {
        "policy": "IIOEN_SEGMENT_IDENTITY_V1",
        "description": "ID numbers, passports, personal identity, and account identity data.",
        "allowed_operations": ["encrypt", "decrypt", "verify", "redact"],
    },
    "support": {
        "policy": "IIOEN_SEGMENT_SUPPORT_V1",
        "description": "Customer support previews and safer operational workflows.",
        "allowed_operations": ["encrypt", "decrypt", "verify", "redact"],
    },
    "internal": {
        "policy": "IIOEN_SEGMENT_INTERNAL_V1",
        "description": "Internal company data and back-office workflows.",
        "allowed_operations": ["encrypt", "decrypt", "verify", "redact"],
    },
    "production": {
        "policy": "IIOEN_SEGMENT_PRODUCTION_V1",
        "description": "High-trust production workload data.",
        "allowed_operations": ["encrypt", "decrypt", "verify", "redact"],
    },
}


def normalise_segment(segment: str | None) -> str:
    if not segment:
        return "general"

    return segment.strip().lower().replace(" ", "_")


def get_segment_policy(segment: str | None) -> dict[str, Any]:
    segment_name = normalise_segment(segment)

    policy = SEGMENT_POLICIES.get(segment_name)

    if not policy:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown segment '{segment_name}'. Use one of: {', '.join(SEGMENT_POLICIES.keys())}",
        )

    return {
        "segment": segment_name,
        **policy,
    }


def validate_segment_operation(segment: str | None, operation: str) -> dict[str, Any]:
    policy = get_segment_policy(segment)

    if operation not in policy["allowed_operations"]:
        raise HTTPException(
            status_code=403,
            detail=f"Operation '{operation}' is not allowed for segment '{policy['segment']}'",
        )

    return policy


def build_segment_aad(
    aad: dict[str, Any] | None,
    segment: str | None,
    environment: str | None = None,
) -> dict[str, Any]:
    policy = get_segment_policy(segment)

    clean_environment = (environment or "default").strip().lower().replace(" ", "_")

    base_aad = dict(aad or {})

    base_aad["_iioen_segment_context"] = {
        "version": "IIOEN_SEGMENT_CONTEXT_V1",
        "segment": policy["segment"],
        "policy": policy["policy"],
        "environment": clean_environment,
    }

    return base_aad


def segment_response_metadata(
    segment: str | None,
    environment: str | None = None,
) -> dict[str, str]:
    policy = get_segment_policy(segment)

    return {
        "segment": policy["segment"],
        "segment_policy": policy["policy"],
        "environment": (environment or "default").strip().lower().replace(" ", "_"),
    }
