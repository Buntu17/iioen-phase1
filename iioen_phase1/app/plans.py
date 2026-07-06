from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException


PLAN_REGISTRY: dict[str, dict[str, Any]] = {
    "free": {
        "display_name": "Free",
        "monthly_request_limit": 1_000,
        "rate_limit_per_minute": 60,
        "rapidapi_plan_name": "Free",
        "launch_note": "Free test tier for developers validating IIOEN.",
    },
    "starter": {
        "display_name": "Starter",
        "monthly_request_limit": 100_000,
        "rate_limit_per_minute": 180,
        "rapidapi_plan_name": "Starter",
        "launch_note": "Entry paid tier for indie developers and small apps.",
    },
    "pro": {
        "display_name": "Pro",
        "monthly_request_limit": 1_000_000,
        "rate_limit_per_minute": 600,
        "rapidapi_plan_name": "Pro",
        "launch_note": "Growth tier for production SaaS apps.",
    },
    "business": {
        "display_name": "Business",
        "monthly_request_limit": 5_000_000,
        "rate_limit_per_minute": 1500,
        "rapidapi_plan_name": "Business",
        "launch_note": "Higher-volume API security tier.",
    },
    "enterprise": {
        "display_name": "Enterprise",
        "monthly_request_limit": 50_000_000,
        "rate_limit_per_minute": 5000,
        "rapidapi_plan_name": "Enterprise",
        "launch_note": "Custom high-volume security infrastructure tier.",
    },
}


ACTIVE_SUBSCRIPTION_STATUSES = {
    "trialing",
    "active",
}


BLOCKED_SUBSCRIPTION_STATUSES = {
    "past_due",
    "suspended",
    "cancelled",
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def default_billing_period_start() -> datetime:
    return utc_now()


def default_billing_period_end() -> datetime:
    return utc_now() + timedelta(days=30)


def normalise_plan_name(plan_name: str | None) -> str:
    if not plan_name:
        return "free"

    return plan_name.strip().lower().replace(" ", "_")


def get_plan(plan_name: str | None) -> dict[str, Any]:
    clean_plan = normalise_plan_name(plan_name)
    plan = PLAN_REGISTRY.get(clean_plan)

    if not plan:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown plan '{clean_plan}'. Use one of: {', '.join(PLAN_REGISTRY.keys())}",
        )

    return {
        "plan_name": clean_plan,
        **plan,
    }


def normalise_subscription_status(status: str | None) -> str:
    if not status:
        return "active"

    clean_status = status.strip().lower().replace(" ", "_")
    allowed = ACTIVE_SUBSCRIPTION_STATUSES | BLOCKED_SUBSCRIPTION_STATUSES

    if clean_status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown subscription status '{clean_status}'. Use one of: {', '.join(sorted(allowed))}",
        )

    return clean_status


def subscription_is_allowed(status: str | None) -> bool:
    return normalise_subscription_status(status) in ACTIVE_SUBSCRIPTION_STATUSES


def plan_names() -> list[str]:
    return list(PLAN_REGISTRY.keys())
