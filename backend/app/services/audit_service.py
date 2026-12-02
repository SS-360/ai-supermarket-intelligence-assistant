"""Security and operational audit log helper."""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from ..models import AuditLog


def log_audit_event(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: Optional[int] = None,
    user_id: Optional[int] = None,
    details: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> None:
    entry = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details[:1000] if details else None,
        ip_address=ip_address,
    )
    db.add(entry)
