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
from app.models import DataKey, Tenant

ACTIVE_ALGORITHM = "A256GCM.v1"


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
        raise RuntimeError("MASTER_KEY_B64 must decode to exactly 32 bytes")
    
    return key


def wrap_data_key(data_key: bytes) -> tuple[str, str]:
    master = AESGCM(get_master_key())
    nonce = os.urandom(12)
    wrapped = master.encrypt(nonce, data_key, b"iioen.phase1.master-wrap")
    return b64e(wrapped), b64e(nonce)


def unwrap_data_key(wrapped_key_b64: str, wrap_nonce_b64: str) -> bytes:
    master = AESGCM(get_master_key())
    
    
    try:
        return master.decrypt(
            b64d(wrap_nonce_b64),
            b64d(wrapped_key_b64),
            b"iioen.phase1.master-wrap",
        )
    except InvalidTag:
        raise HTTPException(status_code=500, detail="Could not unwrap tenant key")
    
    
    
def create_data_key(db: Session, tenant: Tenant) -> DataKey:
    data_key = AESGCM.generate_key(bit_length=256)
    wrapped_key_b64, wrap_nonce_b64 = wrap_data_key(data_key)
    
    
    db.query(DataKey).filter(
        DataKey.tenant_id == tenant.id,
        DataKey.is_active == True,
    ).update({"is_active": False})
    
    kid = f"kid_{tenant.id}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
    
    new_key = DataKey(
        tenant_id=tenant.id,
        kid=kid,
        algorithm=ACTIVE_ALGORITHM,
        wrapped_key_b64=wrapped_key_b64,
        wrap_nonce_b64=wrap_nonce_b64,
        is_active=True,
    )
    
    db.add(new_key)
    db.commit()
    db.refresh(new_key)
    
    return new_key


def get_active_key(db: Session, tenant: Tenant) -> DataKey:
    key = db.query(DataKey).filter(
        DataKey.tenant_id == tenant.id,
        DataKey.is_active == True,
    ).first()
    
    
    if not key:
        key = create_data_key(db, tenant)
        
    return key



def get_key_by_kid(db: Session, tenant: Tenant, kid: str) -> DataKey:
    key = db.query(DataKey).filter(
        DataKey.tenant_id == tenant.id,
        DataKey.kid == kid,
    ).first()
    
    if not key:
        raise HTTPException(status_code=400, detail="Unknown key id for this tenant")
 
    return key


def encrypt_payload(data: Any, key: DataKey, aad: dict[str, Any] | None = None) -> dict[str, Any]:
    if key.algorithm != ACTIVE_ALGORITHM:
        raise HTTPException(status_code=500, detail="Unsupported active algorithm")
    
    data_key = unwrap_data_key(key.wrapped_key_b64, key.wrap_nonce_b64)
    aesgcm = AESGCM(data_key)
    
    nonce = os.urandom(12)
    plaintext = canonical_json(data)
    aad_bytes = canonical_json(aad or {})
    
    ciphertext = aesgcm.encrypt(nonce, plaintext, aad_bytes)
    
    return {
        "iioen": "v1",
        "alg": key.algorithm,
        "kid": key.kid,
        "nonce": b64e(nonce),
        "ciphertext": b64e(ciphertext),
        "aad_sha256": hashlib.sha256(aad_bytes).hexdigest(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    
    
def decrypt_payload(envelope: dict[str, Any], key: DataKey, aad: dict[str, Any] | None = None) -> Any:
    if envelope.get("alg") != ACTIVE_ALGORITHM:
        raise HTTPException(status_code=400, detail="Unsupported envelope algorithm")
 
    data_key = unwrap_data_key(key.wrapped_key_b64, key.wrap_nonce_b64)
    aesgcm = AESGCM(data_key)
    
    try:
        plaintext = aesgcm.decrypt(
            b64d(envelope["nonce"]),
            b64d(envelope["ciphertext"]),
            canonical_json(aad or {}),
        )
    except KeyError as exc:
        raise HTTPException(status_code=400, detail=f"Missing envelope field: {exc}")
    except InvalidTag:
        raise HTTPException(
            status_code=400,
            detail="Invalid envelope: modified, incorrectly reassembled, wrong key, or wrong context",
        )
    return json.loads(plaintext.decode())


def verify_envelope_shape(envelope: dict[str, Any]) -> tuple[bool, str | None, str | None]:
    alg = envelope.get("alg")
    kid = envelope.get("kid")
    
    
    valid = (
        envelope.get("iioen") == "v1"
        and isinstance(alg, str)
        and isinstance(kid, str)
        and isinstance(envelope.get("nonce"), str)
        and isinstance(envelope.get("ciphertext"), str)
    )
 
    return valid, alg, kid