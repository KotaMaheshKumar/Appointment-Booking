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


def book(*, start_at, patient, now=None):
    now = now or timezone.now()
    taken = BookingError("That time is no longer available. Please choose another.")
    day = timezone.localdate(start_at)
    if start_at not in free_slots(day, now=now, busy=busy_times(now)):
        raise taken
    try:
        with transaction.atomic():
            return Appointment.objects.create(
                patient=patient,
                created_by=patient,
                start_at=start_at,
                end_at=start_at + SLOT_LENGTH,
            )
    except (IntegrityError, OperationalError) as error:
        if _lost_the_slot(error):
            raise taken from error
        raise


def can_cancel(appointment, now=None):
    now = now or timezone.now()
    return (
        appointment.status == Appointment.Status.BOOKED
        and appointment.start_at - now >= CANCEL_NOTICE
    )


def cancel(appointment, now=None):
    if not can_cancel(appointment, now):
        raise BookingError("Appointments can be cancelled up to 2 hours before.")
    appointment.status = Appointment.Status.CANCELLED
    appointment.save(update_fields=["status"])
