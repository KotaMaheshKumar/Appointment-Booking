from datetime import date, datetime, time, timedelta

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from bookings.models import Holiday, WorkingHours
from bookings.slots import free_slots, next_available_day

pytestmark = pytest.mark.django_db

MONDAY = date(2030, 1, 7)


def at(hour, minute=0, day=MONDAY):
    return timezone.make_aware(datetime.combine(day, time(hour, minute)))


@pytest.fixture
def monday_hours():
    return WorkingHours.objects.create(
        weekday=WorkingHours.Weekday.MONDAY,
        start_time=time(9),
        end_time=time(10, 45),
    )


def test_slots_fit_inside_working_hours(monday_hours):
    assert free_slots(MONDAY, now=at(8)) == [at(9), at(9, 30), at(10)]


def test_past_times_are_hidden(monday_hours):
    assert free_slots(MONDAY, now=at(9, 30)) == [at(10)]


def test_busy_times_are_hidden(monday_hours):
    busy = [(at(9, 30), at(10))]

    assert free_slots(MONDAY, now=at(8), busy=busy) == [at(9), at(10)]


def test_holiday_has_no_slots(monday_hours):
    Holiday.objects.create(date=MONDAY)

    assert free_slots(MONDAY, now=at(8)) == []


def test_day_beyond_booking_window_has_no_slots(monday_hours):
    later = MONDAY + timedelta(weeks=5)

    assert free_slots(later, now=at(8)) == []


def test_next_available_day_skips_holidays(monday_hours):
    Holiday.objects.create(date=MONDAY + timedelta(weeks=1))

    found = next_available_day(MONDAY, now=at(8))

    assert found == MONDAY + timedelta(weeks=2)


def test_overlapping_hours_are_refused(monday_hours):
    overlap = WorkingHours(weekday=0, start_time=time(10), end_time=time(12))

    with pytest.raises(ValidationError):
        overlap.full_clean()


def test_end_must_be_after_start():
    backwards = WorkingHours(weekday=0, start_time=time(12), end_time=time(9))

    with pytest.raises(ValidationError):
        backwards.full_clean()


@pytest.mark.parametrize("value", ["", "not-a-date", "1999-01-01", "9999-12-31"])
def test_slots_page_copes_with_any_date(client, value):
    response = client.get(reverse("available_slots"), {"date": value})

    assert response.status_code == 200
