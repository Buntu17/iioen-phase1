from sqlalchemy import text

from app.database import engine


def run_phase3_migrations():
    """
    Lightweight development migration for Phase 3.

    This keeps the existing Codespaces/Postgres database usable after adding
    paid-product fields to the tenants table.

    Later, before production, this should be replaced by Alembic migrations.
    """

    statements = [
        """
        ALTER TABLE tenants
        ADD COLUMN IF NOT EXISTS rate_limit_per_minute INTEGER DEFAULT 60
        """,
        """
        ALTER TABLE tenants
        ADD COLUMN IF NOT EXISTS subscription_status VARCHAR(50) DEFAULT 'active'
        """,
        """
        ALTER TABLE tenants
        ADD COLUMN IF NOT EXISTS billing_period_start TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        """,
        """
        ALTER TABLE tenants
        ADD COLUMN IF NOT EXISTS billing_period_end TIMESTAMP DEFAULT CURRENT_TIMESTAMP + INTERVAL '30 days'
        """,
        """
        ALTER TABLE tenants
        ADD COLUMN IF NOT EXISTS rapidapi_user VARCHAR(200)
        """,
        """
        ALTER TABLE tenants
        ADD COLUMN IF NOT EXISTS rapidapi_subscription VARCHAR(200)
        """,
        """
        ALTER TABLE tenants
        ADD COLUMN IF NOT EXISTS rapidapi_plan VARCHAR(100)
        """,
        """
        UPDATE tenants
        SET rate_limit_per_minute = 60
        WHERE rate_limit_per_minute IS NULL
        """,
        """
        UPDATE tenants
        SET subscription_status = 'active'
        WHERE subscription_status IS NULL
        """,
        """
        UPDATE tenants
        SET billing_period_start = CURRENT_TIMESTAMP
        WHERE billing_period_start IS NULL
        """,
        """
        UPDATE tenants
        SET billing_period_end = CURRENT_TIMESTAMP + INTERVAL '30 days'
        WHERE billing_period_end IS NULL
        """,
    ]

    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))
