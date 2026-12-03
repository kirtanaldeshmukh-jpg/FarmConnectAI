from typing import Optional
from sqlalchemy.orm import Session
from app.models.audit import AdminAuditLog
from app.models.user import User


def log_admin_action(
    db: Session,
    admin_user: User,
    action: str,
    entity_type: str,
    entity_id: Optional[str | int] = None,
    details: Optional[str] = None,
) -> AdminAuditLog:
    entry = AdminAuditLog(
        admin_id=admin_user.id,
        admin_email=admin_user.email,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=details,
    )
    db.add(entry)
    return entry
