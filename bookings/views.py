from datetime import date, datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods

from .models import Appointment
from .services import BookingError, book, busy_times, can_cancel, cancel
from .slots import booking_window, free_slots, next_available_day


def group_by_part_of_day(slots):
    """Split times into labelled groups, leaving out empty ones."""
    groups = {"Morning": [], "Afternoon": [], "Evening": []}
    for slot in slots:
        hour = timezone.localtime(slot).hour
        label = "Morning" if hour < 12 else "Afternoon" if hour < 17 else "Evening"
        groups[label].append(slot)
    return [(label, times) for label, times in groups.items() if times]


@require_GET
def available_slots(request):
    now = timezone.now()
    first_day, last_day = booking_window(now)
    try:
        day = date.fromisoformat(request.GET.get("date", ""))
    except ValueError:
        day = first_day
    day = min(max(day, first_day), last_day)

    busy = busy_times(now)
    slots = free_slots(day, now=now, busy=busy)
    next_day = None if slots else next_available_day(day, now=now, busy=busy)
    context = {
        "day": day,
        "first_day": first_day,
        "last_day": last_day,
        "slots": slots,
        "groups": group_by_part_of_day(slots),
        "next_day": next_day,
    }
    return render(request, "bookings/slots.html", context)


def _parse_start(value):
    """Turn text from the address into a time, or None if it is not valid."""
    try:
        start = datetime.fromisoformat(value)
    except ValueError:
        return None
    return None if timezone.is_naive(start) else start


@login_required
@require_http_methods(["GET", "POST"])
def confirm_booking(request):
    data = request.POST if request.method == "POST" else request.GET
    start = _parse_start(data.get("start", ""))
    if start is None:
        return redirect("available_slots")

    if request.method == "POST":
        try:
            book(start_at=start, patient=request.user)
        except BookingError as error:
            messages.error(request, str(error))
            return redirect("available_slots")
        messages.success(request, "Your appointment is booked.")
        return redirect("my_appointments")

    return render(request, "bookings/confirm.html", {"start": start})


@login_required
@require_GET
def my_appointments(request):
    now = timezone.now()
    upcoming = request.user.appointments.filter(
        status=Appointment.Status.BOOKED, end_at__gt=now
    )
    rows = [(item, can_cancel(item, now)) for item in upcoming]
    return render(request, "bookings/my_appointments.html", {"rows": rows})


@login_required
@require_http_methods(["GET", "POST"])
def cancel_appointment(request, pk):
    # Filtering by patient stops people seeing or cancelling others' bookings.
    appointment = get_object_or_404(Appointment, pk=pk, patient=request.user)
    if request.method == "POST":
        try:
            cancel(appointment)
        except BookingError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, "Your appointment is cancelled.")
        return redirect("my_appointments")
    return render(request, "bookings/cancel.html", {"appointment": appointment})
