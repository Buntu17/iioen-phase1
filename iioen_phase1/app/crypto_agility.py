import base64
import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.models import KeyVersion, Tenant


def b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode()


def b64d(value: str) -> bytes:
    return base64.urlsafe_b64decode(value.encode())


def canonical_json(value: Any) -> bytes:
    return json.dumps(
        value,
        separators=(",", ":"),
        sort_keys=True,
        ensure_ascii=False,
    ).encode()


def get_master_key() -> bytes:
    key = b64d(settings.master_key_b64)

    if len(key) != 32:
        raise RuntimeError("MASTER_KEY_B64 must decode to 32 bytes")

    return key


def wrap_data_key(data_key: bytes) -> tuple[str, str]:
    master = AESGCM(get_master_key())
    nonce = os.urandom(12)
    wrapped = master.encrypt(nonce, data_key, b"iioen.master-wrap.v1")

    return b64e(wrapped), b64e(nonce)


def unwrap_data_key(wrapped_key_b64: str, wrap_nonce_b64: str) -> bytes:
    master = AESGCM(get_master_key())

    try:
        return master.decrypt(
            b64d(wrap_nonce_b64),
            b64d(wrapped_key_b64),
            b"iioen.master-wrap.v1",
        )
    except InvalidTag:
        raise HTTPException(status_code=500, detail="Key unwrap failed")


def create_key_version(
    db: Session,
    tenant: Tenant,
    algorithm: str = "A256GCM.v1",
) -> KeyVersion:
    if algorithm != "A256GCM.v1":
        raise ValueError("Unsupported algorithm in this build")

    data_key = AESGCM.generate_key(bit_length=256)
    wrapped_key_b64, wrap_nonce_b64 = wrap_data_key(data_key)

    kid = f"kid_{tenant.id}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"

    db.query(KeyVersion).filter(
        KeyVersion.tenant_id == tenant.id,
        KeyVersion.is_active == True,
    ).update({"is_active": False})

    key_version = KeyVersion(
        tenant_id=tenant.id,
        kid=kid,
        algorithm=algorithm,
        wrapped_key_b64=wrapped_key_b64,
        wrap_nonce_b64=wrap_nonce_b64,
        is_active=True,
    )

    db.add(key_version)
    db.commit()
    db.refresh(key_version)

    return key_version


def get_active_key(db: Session, tenant: Tenant) -> KeyVersion:
    key_version = (
        db.query(KeyVersion)
        .filter(
            KeyVersion.tenant_id == tenant.id,
            KeyVersion.is_active == True,
        )
        .first()
    )

    if not key_version:
        key_version = create_key_version(db, tenant)

    return key_version


def get_key_by_kid(db: Session, tenant: Tenant, kid: str) -> KeyVersion:
    key_version = (
        db.query(KeyVersion)
        .filter(
            KeyVersion.tenant_id == tenant.id,
            KeyVersion.kid == kid,
        )
        .first()
    )

    if not key_version:
        raise HTTPException(status_code=400, detail="Unknown key id")

    return key_version


class A256GCMV1:
    name = "A256GCM.v1"

    @staticmethod
    def encrypt(
        data: Any,
        key_version: KeyVersion,
        aad: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        key = unwrap_data_key(
            key_version.wrapped_key_b64,
            key_version.wrap_nonce_b64,
        )

        aesgcm = AESGCM(key)
        nonce = os.urandom(12)

        plaintext = canonical_json(data)
        aad_bytes = canonical_json(aad or {})

        ciphertext = aesgcm.encrypt(nonce, plaintext, aad_bytes)

        return {
            "iioen": "v1",
            "alg": A256GCMV1.name,
            "kid": key_version.kid,
            "nonce": b64e(nonce),
            "ciphertext": b64e(ciphertext),
            "aad_sha256": hashlib.sha256(aad_bytes).hexdigest(),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def decrypt(
        envelope: dict[str, Any],
        key_version: KeyVersion,
        aad: dict[str, Any] | None = None,
    ) -> Any:
        key = unwrap_data_key(
            key_version.wrapped_key_b64,
            key_version.wrap_nonce_b64,
        )

        aesgcm = AESGCM(key)

        try:
            plaintext = aesgcm.decrypt(
                b64d(envelope["nonce"]),
                b64d(envelope["ciphertext"]),
                canonical_json(aad or {}),
            )
        except InvalidTag:
            raise HTTPException(
                status_code=400,
                detail="Invalid envelope: modified, reassembled incorrectly, or wrong key/context",
            )

        return json.loads(plaintext.decode())


ALGORITHM_REGISTRY = {
    A256GCMV1.name: A256GCMV1,
}


def encrypt_with_registry(
    data: Any,
    key_version: KeyVersion,
    aad: dict[str, Any] | None = None,
) -> dict[str, Any]:
    algorithm = ALGORITHM_REGISTRY.get(key_version.algorithm)

    if not algorithm:
        raise HTTPException(status_code=500, detail="Unsupported active algorithm")

    return algorithm.encrypt(data, key_version, aad)


def decrypt_with_registry(
    envelope: dict[str, Any],
    key_version: KeyVersion,
    aad: dict[str, Any] | None = None,
) -> Any:
    alg = envelope.get("alg")
    algorithm = ALGORITHM_REGISTRY.get(alg)

    if not algorithm:
        raise HTTPException(status_code=400, detail="Unsupported envelope algorithm")

    return algorithm.decrypt(envelope, key_version, aad)
