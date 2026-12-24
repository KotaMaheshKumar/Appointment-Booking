"""Rules for booking and cancelling. Web pages and the API both use these."""

from datetime import timedelta

from django.db import IntegrityError, OperationalError, transaction
from django.utils import timezone
from psycopg import errors

from .models import OVERLAP_CONSTRAINT, Appointment
from .slots import SLOT_LENGTH, free_slots

CANCEL_NOTICE = timedelta(hours=2)


class BookingError(Exception):
    """A rule stopped the action. The message is safe to show to users."""


def busy_times(now):
    return list(
        Appointment.objects.filter(
            status=Appointment.Status.BOOKED, end_at__gt=now
        ).values_list("start_at", "end_at")
    )


def _lost_the_slot(error):
    """True if the database refused because someone else took the time."""
    cause = error.__cause__
    if isinstance(cause, errors.DeadlockDetected):
        return True
    return (
        isinstance(cause, errors.ExclusionViolation)
        and cause.diag.constraint_name == OVERLAP_CONSTRAINT
    )


def _create_booking(start_at, now, **details):
    taken = BookingError("That time is no longer available. Please choose another.")
    day = timezone.localdate(start_at)
    if start_at not in free_slots(day, now=now, busy=busy_times(now)):
        raise taken
    try:
        with transaction.atomic():
            return Appointment.objects.create(
                start_at=start_at, end_at=start_at + SLOT_LENGTH, **details
            )
    except (IntegrityError, OperationalError) as error:
        if _lost_the_slot(error):
            raise taken from error
        raise


def book(*, start_at, patient, now=None):
    now = now or timezone.now()
    return _create_booking(start_at, now, patient=patient, created_by=patient)


def book_walk_in(*, start_at, name, phone, staff, now=None):
    now = now or timezone.now()
    return _create_booking(
        start_at, now, walk_in_name=name, walk_in_phone=phone, created_by=staff
    )


def can_cancel(appointment, now=None):
    now = now or timezone.now()
    return (
        appointment.status == Appointment.Status.BOOKED
        and appointment.start_at - now >= CANCEL_NOTICE
    )


def _mark_cancelled(appointment):
    appointment.status = Appointment.Status.CANCELLED
    appointment.save(update_fields=["status"])


def cancel(appointment, now=None):
    """Cancel on behalf of a patient, who must give enough notice."""
    if not can_cancel(appointment, now):
        raise BookingError("Appointments can be cancelled up to 2 hours before.")
    _mark_cancelled(appointment)


def cancel_by_staff(appointment):
    """Staff may cancel at any time, for example when the doctor is away."""
    if appointment.status != Appointment.Status.BOOKED:
        raise BookingError("This appointment is already cancelled.")
    _mark_cancelled(appointment)
