from typing import Any


PRODUCT_INFO: dict[str, Any] = {
    "name": "IIOEN",
    "pronunciation": "Eon",
    "full_name": "Intelligently Integrated Online Encrypted Network",
    "launch_mode": "RapidAPI-first",
    "category": "Cybersecurity / Encryption / API Security",
    "tagline": "Zero-trust encryption, redaction, segmentation, and crypto incident signals for API data.",
    "short_description": (
        "IIOEN helps developers protect sensitive API data with authenticated encryption, "
        "redaction, zero-trust segmentation, signed request protection, replay prevention, "
        "and defensive crypto incident logging."
    ),
    "core_value": [
        "Encrypt sensitive data before it moves through systems.",
        "Decrypt only with the correct tenant key and segment context.",
        "Redact risky fields before logs, previews, dashboards, and support workflows.",
        "Detect suspicious cryptographic access patterns through Beacon events.",
        "Launch through RapidAPI first, with solo infrastructure planned only after traction.",
    ],
    "ideal_users": [
        "SaaS founders",
        "Fintech builders",
        "API-first startups",
        "Internal tooling teams",
        "Developers handling customer, payment, or identity data",
    ],
    "not_a_replacement_for": [
        "Full cloud security architecture",
        "Legal compliance advice",
        "Database access control",
        "Identity provider security",
        "Security operations teams",
    ],
}


ENDPOINT_REFERENCE: list[dict[str, Any]] = [
    {
        "method": "GET",
        "path": "/rapidapi/health",
        "purpose": "Confirms RapidAPI gateway compatibility and proxy-secret validation.",
        "requires_body": False,
    },
    {
        "method": "GET",
        "path": "/rapidapi/v1/usage",
        "purpose": "Returns the RapidAPI customer's internal IIOEN plan, quota, usage, and billing window.",
        "requires_body": False,
    },
    {
        "method": "POST",
        "path": "/rapidapi/v1/encrypt",
        "purpose": "Encrypts JSON data using the customer's tenant key and optional segment context.",
        "requires_body": True,
    },
    {
        "method": "POST",
        "path": "/rapidapi/v1/decrypt",
        "purpose": "Decrypts an IIOEN envelope only when key, tenant, AAD, segment, and environment match.",
        "requires_body": True,
    },
    {
        "method": "POST",
        "path": "/rapidapi/v1/verify",
        "purpose": "Checks whether an envelope has the expected IIOEN structure and metadata.",
        "requires_body": True,
    },
    {
        "method": "POST",
        "path": "/rapidapi/v1/redact",
        "purpose": "Masks sensitive fields for safer logs, previews, support workflows, and dashboards.",
        "requires_body": True,
    },
]


EXAMPLE_PAYLOADS: dict[str, Any] = {
    "encrypt": {
        "data": {
            "customer": "Demo Customer",
            "email": "demo.customer@example.com",
            "amount": 299,
            "currency": "ZAR",
            "card_token": "tok_demo_only",
        },
        "aad": {
            "purpose": "rapidapi-demo",
            "app": "demo-client",
        },
        "segment": "payments",
        "environment": "production",
        "redact_preview": True,
    },
    "decrypt": {
        "envelope": {
            "note": "Paste a real envelope returned by /rapidapi/v1/encrypt here."
        },
        "aad": {
            "purpose": "rapidapi-demo",
            "app": "demo-client",
        },
        "segment": "payments",
        "environment": "production",
    },
    "verify": {
        "envelope": {
            "note": "Paste a real envelope returned by /rapidapi/v1/encrypt here."
        }
    },
    "redact": {
        "data": {
            "name": "Demo Customer",
            "email": "demo.customer@example.com",
            "phone": "+27 82 123 4567",
            "card_number": "4111111111111111",
            "api_key": "secret-demo-key",
        }
    },
}


LAUNCH_CHECKLIST: list[dict[str, Any]] = [
    {
        "area": "Deployment",
        "items": [
            "Deploy the API to a public HTTPS host.",
            "Set APP_ENV=production.",
            "Use strong production values for MASTER_KEY_B64, API_KEY_PEPPER, ADMIN_TOKEN, and RAPIDAPI_PROXY_SECRET.",
            "Set RAPIDAPI_REQUIRE_PROXY_SECRET=true.",
            "Confirm /health returns healthy.",
        ],
    },
    {
        "area": "RapidAPI Gateway",
        "items": [
            "Add the deployed base URL to the RapidAPI provider dashboard.",
            "Configure the RapidAPI proxy secret to match RAPIDAPI_PROXY_SECRET.",
            "Confirm /rapidapi/health works through RapidAPI.",
            "Confirm direct requests without X-RapidAPI-Proxy-Secret are blocked.",
        ],
    },
    {
        "area": "Product Listing",
        "items": [
            "Use the IIOEN tagline and short description.",
            "List the five customer-facing endpoints.",
            "Add example requests for encrypt, decrypt, verify, redact, and usage.",
            "Make clear that RapidAPI is the launch channel.",
        ],
    },
    {
        "area": "Security",
        "items": [
            "Never expose .env files.",
            "Never commit tenant response JSON files.",
            "Never publish admin endpoints as customer endpoints.",
            "Confirm Beacon logs suspicious access attempts.",
            "Confirm wrong segment decrypt fails.",
        ],
    },
    {
        "area": "Smoke Test",
        "items": [
            "Run test_rapidapi_gateway.py.",
            "Run test_rapidapi_customer_endpoints.py.",
            "Run test_rapidapi_launch_polish.py.",
            "Confirm all expected results are reached before launch.",
        ],
    },
]


def get_product_info() -> dict[str, Any]:
    return PRODUCT_INFO


def get_endpoint_reference() -> dict[str, Any]:
    return {
        "service": "IIOEN",
        "launch_mode": "RapidAPI-first",
        "endpoints": ENDPOINT_REFERENCE,
    }


def get_example_payloads() -> dict[str, Any]:
    return {
        "service": "IIOEN",
        "examples": EXAMPLE_PAYLOADS,
    }


def get_launch_checklist() -> dict[str, Any]:
    return {
        "service": "IIOEN",
        "launch_mode": "RapidAPI-first",
        "checklist": LAUNCH_CHECKLIST,
    }
