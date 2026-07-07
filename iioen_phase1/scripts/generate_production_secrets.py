import base64
import secrets


def random_urlsafe(length: int = 48) -> str:
    return secrets.token_urlsafe(length)


def master_key_b64() -> str:
    return base64.b64encode(secrets.token_bytes(32)).decode()


print("IIOEN production secret candidates")
print("--------------------------------")
print(f"MASTER_KEY_B64={master_key_b64()}")
print(f"API_KEY_PEPPER={random_urlsafe(64)}")
print(f"ADMIN_TOKEN={random_urlsafe(64)}")
print(f"RAPIDAPI_PROXY_SECRET={random_urlsafe(64)}")
print()
print("Copy these into your production host environment variables.")
print("Do not commit them.")
