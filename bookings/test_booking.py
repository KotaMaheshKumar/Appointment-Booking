from datetime import datetime, time, timedelta
from threading import Barrier, Thread

import pytest
from django.db import IntegrityError, connection, transaction
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from bookings.models import Appointment, WorkingHours
from bookings.services import BookingError, book, cancel


def tomorrow_at(hour, minute=0):
    day = timezone.localdate() + timedelta(days=1)
    return timezone.make_aware(datetime.combine(day, time(hour, minute)))


def make_patient(email):
    return User.objects.create_user(
        email=email, password="a-long-test-password-42", full_name="Test Patient"
    )


@pytest.fixture
def hours(db):
    for weekday in range(7):
        WorkingHours.objects.create(
            weekday=weekday, start_time=time(9), end_time=time(17)
        )


@pytest.fixture
def patient(db):
    return make_patient("asha@example.com")


def test_patient_can_book_a_free_slot(hours, patient):
    appointment = book(start_at=tomorrow_at(10), patient=patient)

    assert appointment.end_at == tomorrow_at(10, 30)


def test_taken_slot_is_refused(hours, patient):
    book(start_at=tomorrow_at(10), patient=patient)

    with pytest.raises(BookingError):
        book(start_at=tomorrow_at(10), patient=make_patient("ravi@example.com"))


def test_time_that_is_not_a_slot_is_refused(hours, patient):
    with pytest.raises(BookingError):
        book(start_at=tomorrow_at(10, 7), patient=patient)


def test_database_itself_rejects_overlap(hours, patient):
    book(start_at=tomorrow_at(10), patient=patient)

    with pytest.raises(IntegrityError), transaction.atomic():
        Appointment.objects.create(
            patient=patient,
            created_by=patient,
            start_at=tomorrow_at(10, 15),
            end_at=tomorrow_at(10, 45),
        )


def test_cancelled_slot_can_be_booked_again(hours, patient):
    first = book(start_at=tomorrow_at(10), patient=patient)
    cancel(first)

    second = book(start_at=tomorrow_at(10), patient=patient)

    assert second.pk != first.pk


def test_late_cancellation_is_refused(hours, patient):
    appointment = book(start_at=tomorrow_at(10), patient=patient)
    one_hour_before = appointment.start_at - timedelta(hours=1)

    with pytest.raises(BookingError):
        cancel(appointment, now=one_hour_before)


def test_booking_through_the_website(client, hours, patient):
    client.force_login(patient)
    data = {"start": tomorrow_at(11).isoformat()}

    assert client.get(reverse("confirm_booking"), data).status_code == 200
    response = client.post(reverse("confirm_booking"), data)

    assert response.url == reverse("my_appointments")
    assert patient.appointments.get().start_at == tomorrow_at(11)
    assert client.get(response.url).status_code == 200


def test_visitor_must_log_in_to_book(client, hours):
    data = {"start": tomorrow_at(11).isoformat()}

    response = client.post(reverse("confirm_booking"), data)

    assert response.url.startswith(reverse("login"))
    assert not Appointment.objects.exists()


@pytest.mark.parametrize("value", ["", "nonsense", "2030-01-01T10:00"])
def test_bad_start_time_returns_to_slots(client, patient, value):
    client.force_login(patient)

    response = client.get(reverse("confirm_booking"), {"start": value})

    assert response.url == reverse("available_slots")


def test_patient_cannot_cancel_someone_elses_booking(client, hours, patient):
    appointment = book(start_at=tomorrow_at(10), patient=patient)
    client.force_login(make_patient("ravi@example.com"))

    response = client.post(reverse("cancel_appointment", args=[appointment.pk]))

    assert response.status_code == 404
    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.BOOKED


@pytest.mark.django_db(transaction=True)
def test_two_people_booking_at_once_only_one_wins(hours):
    patients = [make_patient("a@example.com"), make_patient("b@example.com")]
    start_line = Barrier(len(patients))
    results = []

    def attempt(person):
        try:
            start_line.wait()
            book(start_at=tomorrow_at(10), patient=person)
            results.append("booked")
        except BookingError:
            results.append("refused")
        finally:
            connection.close()

    threads = [Thread(target=attempt, args=[person]) for person in patients]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(results) == ["booked", "refused"]
