"""Backend role-based access control (RBAC) enforced in service functions."""

from __future__ import annotations

from dataclasses import dataclass

from src.config import ROLE_LABELS, ROLE_LIBRARIAN, ROLE_STUDENT


class PermissionDeniedError(PermissionError):
    """Raised when an actor attempts an action outside their role scope."""


@dataclass(frozen=True)
class Actor:
    role: str
    name: str
    member_id: int | None = None
    member_code: str | None = None

    @property
    def is_librarian(self) -> bool:
        return self.role == ROLE_LIBRARIAN

    @property
    def is_student(self) -> bool:
        return self.role == ROLE_STUDENT

    @property
    def display_role(self) -> str:
        return ROLE_LABELS.get(self.role, self.role)


def require_librarian(actor: Actor, action_label: str) -> None:
    if not actor.is_librarian:
        raise PermissionDeniedError(
            f"Access denied: '{action_label}' requires Librarian privileges "
            f"(current role: {actor.display_role})."
        )


def require_self_or_librarian(actor: Actor, target_member_id: int, action_label: str) -> None:
    if actor.is_librarian:
        return
    if actor.is_student and actor.member_id == target_member_id:
        return
    raise PermissionDeniedError(
        f"Access denied: '{action_label}' is only permitted for your own member account "
        f"or by a Librarian."
    )
