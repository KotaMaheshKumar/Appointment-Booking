from datetime import date

from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET

from .slots import booking_window, free_slots, next_available_day


@require_GET
def available_slots(request):
    now = timezone.now()
    first_day, last_day = booking_window(now)
    try:
        day = date.fromisoformat(request.GET.get("date", ""))
    except ValueError:
        day = first_day
    day = min(max(day, first_day), last_day)

    slots = free_slots(day, now=now)
    context = {
        "day": day,
        "first_day": first_day,
        "last_day": last_day,
        "slots": slots,
        "next_day": None if slots else next_available_day(day, now=now),
    }
    return render(request, "bookings/slots.html", context)
