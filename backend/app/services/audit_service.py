import uuid
from sqlalchemy.orm import Session
from app.models.audit import AuditLog


def log_action(
    db: Session,
    action: str,
    user_id=None,
    resource_type: str = None,
    resource_id=None,
    ip_address: str = None,
    details: dict = None,
):
    log = AuditLog(
        user_id=uuid.UUID(str(user_id)) if user_id else None,
        action=action,
        resource_type=resource_type,
        resource_id=uuid.UUID(str(resource_id)) if resource_id else None,
        ip_address=str(ip_address) if ip_address else None,
        details=details or {},
    )
    db.add(log)
    db.commit()
