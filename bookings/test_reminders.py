from datetime import datetime, timedelta

import pytest
from django.core.management import CommandError, call_command
from django.utils import timezone

from bookings import reminders
from bookings.models import Appointment
from bookings.reminders import send_due_reminders
from bookings.test_booking import make_patient

pytestmark = pytest.mark.django_db

NOW = timezone.make_aware(datetime(2030, 1, 7, 9))


@pytest.fixture
def patient():
    return make_patient("asha@example.com")


def make_appointment(patient, hours_ahead=20, now=NOW, **changes):
    start = now + timedelta(hours=hours_ahead)
    details = {
        "patient": patient,
        "created_by": patient,
        "start_at": start,
        "end_at": start + timedelta(minutes=30),
    }
    return Appointment.objects.create(**details | changes)


def test_reminder_is_sent_only_once(patient, mailoutbox):
    appointment = make_appointment(patient)

    assert send_due_reminders(NOW) == (1, 0)
    assert send_due_reminders(NOW) == (0, 0)

    assert [mail.to for mail in mailoutbox] == [["asha@example.com"]]
    assert "Tuesday, 8 January 2030, 05:00 AM" in mailoutbox[0].body
    appointment.refresh_from_db()
    assert appointment.reminder_sent_at == NOW


@pytest.mark.parametrize("hours_ahead", [-1, 25])
def test_past_and_distant_appointments_wait(patient, mailoutbox, hours_ahead):
    make_appointment(patient, hours_ahead)

    assert send_due_reminders(NOW) == (0, 0)
    assert not mailoutbox


def test_cancelled_appointment_gets_no_reminder(patient, mailoutbox):
    make_appointment(patient, status=Appointment.Status.CANCELLED)

    assert send_due_reminders(NOW) == (0, 0)


def test_walk_in_gets_no_reminder(patient, mailoutbox):
    make_appointment(
        None, created_by=patient, walk_in_name="Meena", walk_in_phone="9876543210"
    )

    assert send_due_reminders(NOW) == (0, 0)


def test_failed_email_is_tried_again(patient, mailoutbox, monkeypatch):
    make_appointment(patient)

    def broken(**kwargs):
        raise OSError("mail server is down")

    with monkeypatch.context() as patch:
        patch.setattr(reminders, "send_mail", broken)
        assert send_due_reminders(NOW) == (0, 1)

    assert send_due_reminders(NOW) == (1, 0)


def test_command_reports_failure(patient, monkeypatch):
    make_appointment(patient, now=timezone.now())
    monkeypatch.setattr(reminders, "send_mail", None)

    with pytest.raises(CommandError):
        call_command("send_reminders")
