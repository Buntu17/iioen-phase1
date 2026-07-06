from datetime import datetime, timedelta

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def default_billing_period_end():
    return datetime.utcnow() + timedelta(days=30)


class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False)

    # API keys are stored as hashes, not plaintext.
    api_key_hash: Mapped[str] = mapped_column(
        String(128),
        unique=True,
        index=True,
        nullable=False,
    )

    signing_secret: Mapped[str] = mapped_column(String(200), nullable=False)

    # Phase 3: RapidAPI-first product plan fields.
    plan_name: Mapped[str] = mapped_column(String(50), default="free")
    monthly_request_limit: Mapped[int] = mapped_column(Integer, default=1000)
    rate_limit_per_minute: Mapped[int] = mapped_column(Integer, default=60)

    # Phase 3: subscription state.
    subscription_status: Mapped[str] = mapped_column(String(50), default="active")
    billing_period_start: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    billing_period_end: Mapped[datetime] = mapped_column(DateTime, default=default_billing_period_end)

    # Phase 3: optional RapidAPI marketplace metadata.
    rapidapi_user: Mapped[str | None] = mapped_column(String(200), nullable=True)
    rapidapi_subscription: Mapped[str | None] = mapped_column(String(200), nullable=True)
    rapidapi_plan: Mapped[str | None] = mapped_column(String(100), nullable=True)

    requests_used: Mapped[int] = mapped_column(Integer, default=0)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    keys = relationship("KeyVersion", back_populates="tenant")


class KeyVersion(Base):
    __tablename__ = "key_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    tenant_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("tenants.id"),
        nullable=False,
    )

    kid: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    algorithm: Mapped[str] = mapped_column(String(80), default="A256GCM.v1")

    wrapped_key_b64: Mapped[str] = mapped_column(Text, nullable=False)
    wrap_nonce_b64: Mapped[str] = mapped_column(String(80), nullable=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    tenant = relationship("Tenant", back_populates="keys")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    tenant_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class BeaconEvent(Base):
    __tablename__ = "beacon_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    tenant_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    event_type: Mapped[str] = mapped_column(String(120), nullable=False)
    severity: Mapped[str] = mapped_column(String(30), nullable=False, default="low")
    risk_score: Mapped[int] = mapped_column(Integer, default=0)

    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(120), nullable=True)

    method: Mapped[str | None] = mapped_column(String(20), nullable=True)
    path: Mapped[str | None] = mapped_column(String(300), nullable=True)

    source_ip: Mapped[str | None] = mapped_column(String(100), nullable=True)
    forwarded_for: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)

    nonce: Mapped[str | None] = mapped_column(String(160), nullable=True)
    body_sha256: Mapped[str | None] = mapped_column(String(128), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
