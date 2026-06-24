from sqlalchemy.orm import Session

from app.models import AuditLog


def write_audit(
    db: Session,
    tenant_id: int | None,
    event_type: str,
    status: str,
    detail: str | None = None,
):
    
    entry = AuditLog(
        tenant_id=tenant_id,
        event_type=event_type,
        status=status,
        detail=detail,
    )
    
    db.add(entry)
    db.commit()