"""Email patients before their appointment, once each."""

import logging
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone

from .models import Appointment

REMIND_BEFORE = timedelta(hours=24)

logger = logging.getLogger(__name__)


def due_reminders(now):
    """Upcoming appointments that still need a reminder.

    Walk-in patients are left out because we have no email address for them.
    """
    return Appointment.objects.filter(
        status=Appointment.Status.BOOKED,
        patient__is_active=True,
        reminder_sent_at__isnull=True,
        start_at__gt=now,
        start_at__lte=now + REMIND_BEFORE,
    ).select_related("patient")


def _send(appointment):
    context = {"appointment": appointment, "clinic_name": settings.CLINIC_NAME}
    send_mail(
        subject=f"Appointment reminder from {settings.CLINIC_NAME}",
        message=render_to_string("bookings/reminder_email.txt", context),
        from_email=None,  # uses DEFAULT_FROM_EMAIL
        recipient_list=[appointment.patient.email],
    )


def send_due_reminders(now=None):
    """Send what is due and return (number sent, number failed)."""
    now = now or timezone.now()
    sent = failed = 0
    for appointment in due_reminders(now):
        # Claim it first, so two runs at once cannot both send it.
        claimed = (
            due_reminders(now).filter(pk=appointment.pk).update(reminder_sent_at=now)
        )
        if not claimed:
            continue
        try:
            _send(appointment)
        except Exception:
            # Release the claim so the next run tries again.
            Appointment.objects.filter(pk=appointment.pk).update(reminder_sent_at=None)
            logger.exception("Reminder failed for appointment %s", appointment.pk)
            failed += 1
        else:
            sent += 1
    return sent, failed
