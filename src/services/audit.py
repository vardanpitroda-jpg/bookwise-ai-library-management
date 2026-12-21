"""Audit logging helper."""

from __future__ import annotations

from sqlalchemy.orm import Session

from src.models import AuditLog
from src.permissions import Actor


def record_audit(
    session: Session,
    actor: Actor,
    action: str,
    entity_type: str,
    entity_ref: str,
    details: str = "",
) -> AuditLog:
    entry = AuditLog(
        actor_role=actor.role,
        actor_name=actor.name,
        action=action,
        entity_type=entity_type,
        entity_ref=entity_ref,
        details=details,
    )
    session.add(entry)
    return entry
