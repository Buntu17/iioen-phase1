from typing import Any

from pydantic import BaseModel, Field


class TenantCreate(BaseModel):
    company_name: str = Field(min_length=2, max_length=200)
    plan_name: str = "free"
    subscription_status: str = "active"


class TenantPublic(BaseModel):
    tenant_id: int
    company_name: str
    plan_name: str
    subscription_status: str
    monthly_request_limit: int
    rate_limit_per_minute: int
    requests_used: int
    is_active: bool


class TenantCreateResponse(BaseModel):
    tenant_id: int
    company_name: str
    api_key: str
    signing_secret: str
    plan_name: str
    subscription_status: str
    monthly_request_limit: int
    rate_limit_per_minute: int
    important: str


class TenantPlanUpdate(BaseModel):
    plan_name: str
    subscription_status: str = "active"


class EncryptRequest(BaseModel):
    data: Any
    aad: dict[str, Any] | None = None
    redact_preview: bool = False
    segment: str = "general"
    environment: str = "default"


class EncryptResponse(BaseModel):
    envelope: dict[str, Any]
    redacted_preview: dict[str, Any] | None = None


class DecryptRequest(BaseModel):
    envelope: dict[str, Any]
    aad: dict[str, Any] | None = None
    segment: str | None = None
    environment: str | None = None


class DecryptResponse(BaseModel):
    data: Any


class VerifyRequest(BaseModel):
    envelope: dict[str, Any]


class VerifyResponse(BaseModel):
    valid_shape: bool
    alg: str | None = None
    kid: str | None = None
    segment: str | None = None
    segment_policy: str | None = None


class UsageResponse(BaseModel):
    tenant_id: int
    company_name: str
    plan_name: str
    subscription_status: str
    requests_used: int
    monthly_request_limit: int
    requests_remaining: int
    rate_limit_per_minute: int
    billing_period_start: str | None = None
    billing_period_end: str | None = None


class PlansResponse(BaseModel):
    plans: dict[str, Any]


class RedactRequest(BaseModel):
    data: Any


class RedactResponse(BaseModel):
    redacted: Any
    policy: str
    note: str


class BeaconEventPublic(BaseModel):
    id: int
    tenant_id: int | None = None
    event_type: str
    severity: str
    risk_score: int
    reason: str | None = None
    request_id: str | None = None
    method: str | None = None
    path: str | None = None
    source_ip: str | None = None
    forwarded_for: str | None = None
    user_agent: str | None = None
    nonce: str | None = None
    body_sha256: str | None = None
    created_at: str | None = None


class BeaconEventsResponse(BaseModel):
    events: list[BeaconEventPublic]
