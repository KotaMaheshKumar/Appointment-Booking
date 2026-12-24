from datetime import time, timedelta

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from bookings.models import Appointment, WorkingHours
from bookings.services import book
from bookings.test_booking import make_patient, tomorrow_at

pytestmark = pytest.mark.django_db

PASSWORD = "a-long-test-password-42"


@pytest.fixture(autouse=True)
def reset_rate_limits():
    cache.clear()


@pytest.fixture
def hours():
    for weekday in range(7):
        WorkingHours.objects.create(
            weekday=weekday, start_time=time(9), end_time=time(17)
        )


@pytest.fixture
def patient():
    return make_patient("asha@example.com")


@pytest.fixture
def api():
    return APIClient()


def log_in(api, email="asha@example.com", password=PASSWORD):
    response = api.post(reverse("api_token"), {"email": email, "password": password})
    if response.status_code == 200:
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
    return response


def test_register_then_log_in(api):
    data = {"email": "Ravi@Example.com", "full_name": "Ravi", "password": PASSWORD}

    response = api.post(reverse("api_register"), data)

    assert response.status_code == 201
    assert "password" not in response.data
    assert not User.objects.get(email="ravi@example.com").is_staff
    assert "refresh" in log_in(api, "ravi@example.com").data


@pytest.mark.parametrize(
    "changes, field",
    [({"email": "ASHA@example.com"}, "email"), ({"password": "123"}, "password")],
)
def test_bad_registration_is_refused(api, patient, changes, field):
    data = {"email": "new@example.com", "full_name": "New", "password": PASSWORD}

    response = api.post(reverse("api_register"), data | changes)

    assert response.status_code == 400
    assert field in response.data


def test_wrong_password_is_refused(api, patient):
    assert log_in(api, password="wrong").status_code == 401


def test_repeated_logins_are_limited(api, patient):
    codes = [log_in(api, password="wrong").status_code for _ in range(11)]

    assert codes[-1] == 429


def test_refresh_token_gives_new_access_token(api, patient):
    refresh = log_in(api).data["refresh"]

    response = api.post(reverse("api_token_refresh"), {"refresh": refresh})

    assert "access" in response.data


def test_password_change_ends_old_logins(api, patient):
    log_in(api)
    patient.set_password("another-long-password-77")
    patient.save()

    assert api.get(reverse("api_appointments")).status_code == 401


def test_password_reset_does_not_reveal_accounts(api, patient, mailoutbox):
    url = reverse("api_password_reset")

    known = api.post(url, {"email": patient.email})
    unknown = api.post(url, {"email": "nobody@example.com"})

    assert known.status_code == unknown.status_code == 202
    assert len(mailoutbox) == 1


def test_visitors_can_see_slots_but_not_appointments(api, hours):
    day = tomorrow_at(9).date()

    slots = api.get(reverse("api_slots"), {"date": day})

    assert slots.data["slots"][0] == tomorrow_at(9).isoformat()
    assert api.get(reverse("api_appointments")).status_code == 401


@pytest.mark.parametrize("query", [{}, {"date": "nonsense"}])
def test_slots_need_a_valid_date(api, query):
    assert api.get(reverse("api_slots"), query).status_code == 400


@pytest.mark.parametrize("day", ["1999-01-01", "9999-12-31"])
def test_dates_outside_the_window_are_empty(api, hours, day):
    response = api.get(reverse("api_slots"), {"date": day})

    assert response.status_code == 200
    assert response.data["slots"] == []


def test_book_list_and_cancel(api, hours, patient):
    log_in(api)
    start = (tomorrow_at(10) + timedelta(days=1)).isoformat()

    created = api.post(reverse("api_appointments"), {"start_at": start})

    assert created.status_code == 201
    assert created.data["can_cancel"] is True
    assert len(api.get(reverse("api_appointments")).data) == 1
    cancelled = api.post(reverse("api_cancel", args=[created.data["id"]]))
    assert cancelled.data["status"] == "cancelled"


def test_taken_slot_gives_conflict(api, hours, patient):
    book(start_at=tomorrow_at(10), patient=make_patient("other@example.com"))
    log_in(api)

    data = {"start_at": tomorrow_at(10).isoformat()}
    response = api.post(reverse("api_appointments"), data)

    assert response.status_code == 409


def test_cannot_see_or_cancel_another_patients_booking(api, hours, patient):
    other = make_patient("other@example.com")
    appointment = book(start_at=tomorrow_at(10), patient=other)
    log_in(api)

    assert api.get(reverse("api_appointments")).data == []
    response = api.post(reverse("api_cancel", args=[appointment.pk]))
    assert response.status_code == 404
    assert Appointment.objects.get().status == "booked"


def test_late_cancellation_gives_conflict(api, hours, patient):
    soon = timezone.now() + timedelta(hours=1)
    appointment = Appointment.objects.create(
        patient=patient,
        created_by=patient,
        start_at=soon,
        end_at=soon + timedelta(minutes=30),
    )
    log_in(api)

    response = api.post(reverse("api_cancel", args=[appointment.pk]))

    assert response.status_code == 409
