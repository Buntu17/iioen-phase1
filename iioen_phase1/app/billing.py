from datetime import timedelta

from sqlalchemy.orm import Session

from app.plans import (
    default_billing_period_end,
    default_billing_period_start,
    get_plan,
    normalise_subscription_status,
    subscription_is_allowed,
    utc_now,
)


def apply_plan_to_tenant(
    tenant,
    plan_name: str,
    subscription_status: str = "active",
):
    plan = get_plan(plan_name)
    clean_status = normalise_subscription_status(subscription_status)

    tenant.plan_name = plan["plan_name"]
    tenant.monthly_request_limit = plan["monthly_request_limit"]
    tenant.rate_limit_per_minute = plan["rate_limit_per_minute"]
    tenant.subscription_status = clean_status

    if not tenant.billing_period_start:
        tenant.billing_period_start = default_billing_period_start()

    if not tenant.billing_period_end:
        tenant.billing_period_end = default_billing_period_end()

    return plan


def ensure_billing_period(db: Session, tenant):
    now = utc_now()

    if not tenant.billing_period_start:
        tenant.billing_period_start = now

    if not tenant.billing_period_end:
        tenant.billing_period_end = now + timedelta(days=30)

    if now >= tenant.billing_period_end:
        tenant.requests_used = 0
        tenant.billing_period_start = now
        tenant.billing_period_end = now + timedelta(days=30)
        db.commit()
        db.refresh(tenant)

    return tenant


def tenant_can_use_api(tenant) -> bool:
    return subscription_is_allowed(tenant.subscription_status)
