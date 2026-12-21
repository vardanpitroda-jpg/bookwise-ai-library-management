"""Reservation queue, priority policy, and hold management service."""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session, joinedload

from src.config import (
    ACTIVE_RES_STATUSES,
    COPY_AVAILABLE,
    COPY_RESERVED,
    MAX_ACTIVE_RESERVATIONS_PER_MEMBER,
    MEMBER_ACTIVE,
    RES_CANCELLED,
    RES_EXPIRED,
    RES_READY,
    RES_WAITING,
    RESERVATION_HOLD_DAYS,
)
from src.database import session_scope, write_transaction
from src.models import Book, BookCopy, Member, Reservation
from src.permissions import Actor, require_self_or_librarian
from src.services.audit import record_audit


class ReservationError(ValueError):
    """Domain validation error for reservation actions."""


def _next_reservation_code(session: Session) -> str:
    max_id = session.execute(select(func.max(Reservation.id))).scalar() or 0
    return f"RS-{int(max_id) + 1:04d}"


def list_reservations(
    engine: Engine,
    actor: Actor,
    status_filter: str = "active",
    book_id: int | None = None,
) -> list[dict[str, object]]:
    with session_scope(engine) as session:
        stmt = (
            select(Reservation)
            .options(
                joinedload(Reservation.book),
                joinedload(Reservation.member),
                joinedload(Reservation.assigned_copy),
            )
            .order_by(Reservation.reserved_at.asc(), Reservation.id.asc())
        )
        if actor.is_student and actor.member_id is not None:
            stmt = stmt.where(Reservation.member_id == actor.member_id)
        if status_filter == "active":
            stmt = stmt.where(Reservation.status.in_(ACTIVE_RES_STATUSES))
        elif status_filter in (RES_WAITING, RES_READY, RES_CANCELLED, RES_EXPIRED, "fulfilled"):
            stmt = stmt.where(Reservation.status == status_filter)
        if book_id is not None:
            stmt = stmt.where(Reservation.book_id == book_id)

        rows = session.execute(stmt).unique().scalars().all()

        # Compute FIFO queue rank per book for active reservations
        all_waiting = session.execute(
            select(Reservation.id, Reservation.book_id)
            .where(Reservation.status.in_(ACTIVE_RES_STATUSES))
            .order_by(Reservation.reserved_at.asc(), Reservation.id.asc())
        ).all()
        ranks: dict[int, int] = {}
        book_pos: dict[int, int] = {}
        for rid, bid in all_waiting:
            book_pos[bid] = book_pos.get(bid, 0) + 1
            ranks[rid] = book_pos[bid]

        return [
            {
                "id": r.id,
                "reservation_code": r.reservation_code,
                "book_id": r.book_id,
                "book_code": r.book.book_code,
                "title": r.book.title,
                "member_id": r.member_id,
                "member_code": r.member.member_code,
                "member_name": r.member.full_name,
                "department": r.member.department,
                "assigned_copy_id": r.assigned_copy_id,
                "assigned_accession": r.assigned_copy.accession_no if r.assigned_copy else "—",
                "reserved_at": r.reserved_at,
                "hold_expires_at": r.hold_expires_at,
                "status": r.status,
                "queue_position": ranks.get(r.id, 0),
                "notes": r.notes,
            }
            for r in rows
        ]


def create_reservation(
    engine: Engine,
    actor: Actor,
    *,
    book_id: int,
    member_id: int,
    notes: str = "",
    idempotency_key: str | None = None,
) -> dict[str, object]:
    """Place a FIFO reservation for a book title.

    Policy:
    - No duplicate active reservations for the same (member, book).
    - Respects max active reservations per member.
    - If an available copy exists and no earlier reservation is waiting, that copy is
      immediately held as `reserved` / `ready_for_pickup` for RESERVATION_HOLD_DAYS.
    """
    require_self_or_librarian(actor, member_id, "Reserve Book")

    with write_transaction(engine) as session:
        if idempotency_key:
            existing_idem = session.execute(
                select(Reservation).where(Reservation.idempotency_key == idempotency_key)
            ).scalar_one_or_none()
            if existing_idem:
                return {
                    "id": existing_idem.id,
                    "reservation_code": existing_idem.reservation_code,
                    "status": existing_idem.status,
                    "idempotent_replay": True,
                }

        member = session.get(Member, member_id)
        if not member:
            raise ReservationError("Member not found.")
        if member.status != MEMBER_ACTIVE:
            raise ReservationError(f"Member {member.member_code} is '{member.status}' and cannot place reservations.")

        book = session.get(Book, book_id)
        if not book or book.is_archived:
            raise ReservationError("Book title not found or archived.")

        dup = session.execute(
            select(Reservation).where(
                Reservation.book_id == book.id,
                Reservation.member_id == member.id,
                Reservation.status.in_(ACTIVE_RES_STATUSES),
            )
        ).scalar_one_or_none()
        if dup:
            raise ReservationError(
                f"{member.full_name} already has an active reservation ({dup.reservation_code}) for '{book.title}'."
            )

        active_count = session.execute(
            select(func.count(Reservation.id)).where(
                Reservation.member_id == member.id,
                Reservation.status.in_(ACTIVE_RES_STATUSES),
            )
        ).scalar() or 0
        if active_count >= MAX_ACTIVE_RESERVATIONS_PER_MEMBER:
            raise ReservationError(
                f"Reservation limit reached ({MAX_ACTIVE_RESERVATIONS_PER_MEMBER} active reservations per member)."
            )

        # Check FIFO queue & available copy
        waiting_ahead = session.execute(
            select(func.count(Reservation.id)).where(
                Reservation.book_id == book.id,
                Reservation.status == RES_WAITING,
            )
        ).scalar() or 0

        avail_copy = None
        if waiting_ahead == 0:
            avail_copy = session.execute(
                select(BookCopy)
                .where(BookCopy.book_id == book.id, BookCopy.status == COPY_AVAILABLE)
                .order_by(BookCopy.accession_no)
                .limit(1)
            ).scalar_one_or_none()

        res_code = _next_reservation_code(session)
        if avail_copy is not None:
            avail_copy.status = COPY_RESERVED
            status = RES_READY
            hold_expires = date.today() + timedelta(days=RESERVATION_HOLD_DAYS)
            note_text = notes.strip() or f"Copy {avail_copy.accession_no} held for pickup until {hold_expires}."
        else:
            status = RES_WAITING
            hold_expires = None
            note_text = notes.strip() or "Queued in FIFO priority order."

        reservation = Reservation(
            reservation_code=res_code,
            book_id=book.id,
            member_id=member.id,
            assigned_copy_id=avail_copy.id if avail_copy else None,
            hold_expires_at=hold_expires,
            status=status,
            notes=note_text,
            idempotency_key=idempotency_key,
        )
        session.add(reservation)
        session.flush()

        record_audit(
            session,
            actor,
            "RESERVATION_CREATED",
            "Reservation",
            reservation.reservation_code,
            f"{member.member_code} reserved '{book.title}' -> status '{status}'.",
        )
        return {
            "id": reservation.id,
            "reservation_code": reservation.reservation_code,
            "status": status,
            "assigned_accession": avail_copy.accession_no if avail_copy else None,
            "hold_expires_at": hold_expires,
            "idempotent_replay": False,
        }


def assign_copy_to_next_waiter(session: Session, copy: BookCopy, actor: Actor) -> Reservation | None:
    """Assign a newly returned/freed copy to the oldest waiting reservation for that title."""
    next_res = session.execute(
        select(Reservation)
        .where(Reservation.book_id == copy.book_id, Reservation.status == RES_WAITING)
        .order_by(Reservation.reserved_at.asc(), Reservation.id.asc())
        .limit(1)
    ).scalar_one_or_none()
    if not next_res:
        copy.status = COPY_AVAILABLE
        return None

    copy.status = COPY_RESERVED
    next_res.assigned_copy_id = copy.id
    next_res.status = RES_READY
    next_res.hold_expires_at = date.today() + timedelta(days=RESERVATION_HOLD_DAYS)
    next_res.notes = f"Assigned returned copy {copy.accession_no}; pickup until {next_res.hold_expires_at}."
    record_audit(
        session,
        actor,
        "RESERVATION_READY",
        "Reservation",
        next_res.reservation_code,
        f"Returned copy {copy.accession_no} held for next FIFO reservation ({next_res.reservation_code}).",
    )
    return next_res


def cancel_reservation(engine: Engine, actor: Actor, reservation_id: int) -> dict[str, object]:
    with write_transaction(engine) as session:
        res = session.get(Reservation, reservation_id)
        if not res:
            raise ReservationError("Reservation not found.")
        require_self_or_librarian(actor, res.member_id, "Cancel Reservation")
        if res.status not in ACTIVE_RES_STATUSES:
            raise ReservationError(f"Reservation {res.reservation_code} is already '{res.status}'.")

        assigned_copy_id = res.assigned_copy_id
        res.status = RES_CANCELLED
        res.assigned_copy_id = None
        res.hold_expires_at = None

        reassigned_to: str | None = None
        if assigned_copy_id is not None:
            copy = session.get(BookCopy, assigned_copy_id)
            if copy and copy.status == COPY_RESERVED:
                next_res = assign_copy_to_next_waiter(session, copy, actor)
                reassigned_to = next_res.reservation_code if next_res else None

        record_audit(
            session,
            actor,
            "RESERVATION_CANCELLED",
            "Reservation",
            res.reservation_code,
            f"Cancelled reservation. Reassigned copy to: {reassigned_to or 'pool (available)'}.",
        )
        return {
            "reservation_code": res.reservation_code,
            "status": RES_CANCELLED,
            "reassigned_to": reassigned_to,
        }
