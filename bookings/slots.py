"""Work out which appointment times are free. Free slots are never stored."""

from datetime import datetime, timedelta

from django.utils import timezone

from .models import Holiday, WorkingHours

SLOT_LENGTH = timedelta(minutes=30)
BOOKING_WINDOW_DAYS = 30


def booking_window(now):
    """Return the first and last dates that can be booked."""
    today = timezone.localdate(now)
    return today, today + timedelta(days=BOOKING_WINDOW_DAYS)


def free_slots(day, *, now=None, busy=()):
    """Return start times that are free on a day.

    busy holds (start, end) pairs that are already taken.
    """
    now = now or timezone.now()
    first_day, last_day = booking_window(now)
    if not first_day <= day <= last_day:
        return []
    if Holiday.objects.filter(date=day).exists():
        return []

    slots = []
    for period in WorkingHours.objects.filter(weekday=day.weekday()):
        start = timezone.make_aware(datetime.combine(day, period.start_time))
        closing = timezone.make_aware(datetime.combine(day, period.end_time))
        while start + SLOT_LENGTH <= closing:
            end = start + SLOT_LENGTH
            taken = any(start < b_end and b_start < end for b_start, b_end in busy)
            if start > now and not taken:
                slots.append(start)
            start = end
    return slots


def next_available_day(after, *, now=None, busy=()):
    """Return the first later day with a free slot, or None."""
    now = now or timezone.now()
    _, last_day = booking_window(now)
    if after >= last_day:
        return None
    day = after + timedelta(days=1)
    while day <= last_day:
        if free_slots(day, now=now, busy=busy):
            return day
        day += timedelta(days=1)
    return None
