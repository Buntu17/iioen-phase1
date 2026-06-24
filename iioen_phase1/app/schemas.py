from typing import Any

from pydantic import BaseModel, Field


class TenantCreate(BaseModel):
    company_name: str = Field(min_length=2, max_length=200)
    plan_name: str = "free"
    monthly_request_limit: int = Field(default=1000, ge=1)


class TenantCreateResponse(BaseModel):
    tenant_id: int
    company_name: str
    api_key: str
    plan_name: str
    monthly_request_limit: int
    important: str


class TenantPublic(BaseModel):
    tenant_id: int
    company_name: str
    plan_name: str
    monthly_request_limit: int
    requests_used: int
    is_active: bool


class EncryptRequest(BaseModel):
    data: Any
    aad: dict[str, Any] | None = None


class EncryptResponse(BaseModel):
    envelope: dict[str, Any]


class DecryptRequest(BaseModel):
    envelope: dict[str, Any]
    aad: dict[str, Any] | None = None


class DecryptResponse(BaseModel):
    data: Any


class VerifyRequest(BaseModel):
    envelope: dict[str, Any]


class VerifyResponse(BaseModel):
    valid_shape: bool
    alg: str | None = None
    kid: str | None = None


class UsageResponse(BaseModel):
    tenant_id: int
    company_name: str
    plan_name: str
    requests_used: int
    monthly_request_limit: int
    requests_remaining: int
