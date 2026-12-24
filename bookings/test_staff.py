from datetime import time, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from bookings.models import Appointment, Holiday, WorkingHours
from bookings.services import book
from bookings.test_booking import make_patient, tomorrow_at


@pytest.fixture
def hours(db):
    for weekday in range(7):
        WorkingHours.objects.create(
            weekday=weekday, start_time=time(9), end_time=time(17)
        )


@pytest.fixture
def patient(db):
    return make_patient("asha@example.com")


def tomorrow():
    return timezone.localdate() + timedelta(days=1)


def walk_in(client, **changes):
    data = {
        "start": tomorrow_at(10).isoformat(),
        "name": "Meena Iyer",
        "phone": "98765 43210",
    }
    url = f"{reverse('staff_new_booking')}?date={tomorrow()}"
    return client.post(url, data | changes)


@pytest.mark.parametrize("name", ["staff_schedule", "staff_new_booking", "staff_hours"])
def test_only_staff_can_open_staff_pages(client, patient, admin_user, name):
    url = reverse(name)
    assert client.get(url).status_code == 302

    client.force_login(patient)
    assert client.get(url).status_code == 403

    client.force_login(admin_user)
    assert client.get(url).status_code == 200


def test_staff_can_book_a_walk_in(admin_client, hours):
    response = walk_in(admin_client)

    assert response.status_code == 302
    assert Appointment.objects.get().walk_in_name == "Meena Iyer"
    assert "Meena Iyer" in admin_client.get(response.url).content.decode()


def test_walk_in_cannot_take_a_booked_time(admin_client, hours, patient):
    book(start_at=tomorrow_at(10), patient=patient)

    response = walk_in(admin_client)

    assert response.status_code == 200
    assert Appointment.objects.count() == 1


def test_walk_in_needs_a_valid_phone(admin_client, hours):
    response = walk_in(admin_client, phone="abc")

    assert "phone" in response.context["form"].errors


def test_schedule_is_in_time_order(admin_client, hours, patient):
    book(start_at=tomorrow_at(11), patient=patient)
    book(start_at=tomorrow_at(9), patient=patient)

    response = admin_client.get(reverse("staff_schedule"), {"date": tomorrow()})

    times = [item.start_at for item in response.context["appointments"]]
    assert times == [tomorrow_at(9), tomorrow_at(11)]


def test_bookings_on_a_new_holiday_are_listed(admin_client, hours, patient):
    appointment = book(start_at=tomorrow_at(10), patient=patient)
    data = {"action": "holiday", "holiday-date": tomorrow().isoformat()}

    admin_client.post(reverse("staff_hours"), data)
    response = admin_client.get(reverse("staff_schedule"))

    assert Holiday.objects.exists()
    assert list(response.context["holiday_conflicts"]) == [appointment]


def test_staff_can_cancel_at_short_notice(admin_client, hours, patient):
    appointment = book(start_at=tomorrow_at(10), patient=patient)

    admin_client.post(reverse("staff_cancel", args=[appointment.pk]))

    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.CANCELLED


def test_patient_cannot_use_staff_cancel(client, hours, patient):
    appointment = book(start_at=tomorrow_at(10), patient=patient)
    client.force_login(patient)

    response = client.post(reverse("staff_cancel", args=[appointment.pk]))

    assert response.status_code == 403


def test_staff_can_add_and_remove_hours(admin_client):
    data = {
        "action": "hours",
        "hours-weekday": "0",
        "hours-start_time": "09:00",
        "hours-end_time": "13:00",
    }
    admin_client.post(reverse("staff_hours"), data)
    period = WorkingHours.objects.get()

    overlap = admin_client.post(reverse("staff_hours"), data)
    assert overlap.status_code == 200
    assert WorkingHours.objects.count() == 1

    admin_client.post(reverse("delete_hours", args=[period.pk]))
    assert not WorkingHours.objects.exists()
