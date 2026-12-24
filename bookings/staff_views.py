"""Screens for clinic staff."""

from datetime import date, datetime
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import HolidayForm, WalkInForm, WorkingHoursForm
from .models import Appointment, Holiday, WorkingHours
from .services import BookingError, book_walk_in, busy_times, cancel_by_staff
from .slots import free_slots


def staff_required(view):
    """Send visitors to log in; refuse logged-in patients."""

    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper


def _requested_day(request):
    try:
        return date.fromisoformat(request.GET.get("date", ""))
    except ValueError:
        return timezone.localdate()


def _booked():
    return Appointment.objects.filter(status=Appointment.Status.BOOKED).select_related(
        "patient"
    )


@staff_required
@require_GET
def schedule(request):
    day = _requested_day(request)
    context = {
        "day": day,
        "appointments": _booked().filter(start_at__date=day),
        "holiday_conflicts": _booked().filter(
            start_at__gt=timezone.now(),
            start_at__date__in=Holiday.objects.values("date"),
        ),
    }
    return render(request, "staff/schedule.html", context)


@staff_required
@require_http_methods(["GET", "POST"])
def new_booking(request):
    now = timezone.now()
    day = _requested_day(request)
    slots = free_slots(day, now=now, busy=busy_times(now))
    form = WalkInForm(request.POST or None, slots=slots)
    if request.method == "POST" and form.is_valid():
        try:
            book_walk_in(
                start_at=datetime.fromisoformat(form.cleaned_data["start"]),
                name=form.cleaned_data["name"],
                phone=form.cleaned_data["phone"],
                staff=request.user,
            )
        except BookingError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, "Appointment booked.")
            return redirect(f"{redirect('staff_schedule').url}?date={day}")
    context = {"day": day, "form": form, "slots": slots}
    return render(request, "staff/new_booking.html", context)


@staff_required
@require_http_methods(["GET", "POST"])
def cancel_booking(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    if request.method == "POST":
        try:
            cancel_by_staff(appointment)
        except BookingError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, "Appointment cancelled. Tell the patient.")
        return redirect("staff_schedule")
    return render(request, "staff/cancel.html", {"appointment": appointment})


@staff_required
@require_http_methods(["GET", "POST"])
def hours(request):
    action = request.POST.get("action")
    hours_form = WorkingHoursForm(
        request.POST if action == "hours" else None, prefix="hours"
    )
    holiday_form = HolidayForm(
        request.POST if action == "holiday" else None, prefix="holiday"
    )
    for form in (hours_form, holiday_form):
        if form.is_bound and form.is_valid():
            form.save()
            messages.success(request, "Saved.")
            return redirect("staff_hours")
    context = {
        "hours_form": hours_form,
        "holiday_form": holiday_form,
        "periods": WorkingHours.objects.all(),
        "holidays": Holiday.objects.filter(date__gte=timezone.localdate()),
    }
    return render(request, "staff/hours.html", context)


@staff_required
@require_POST
def delete_hours(request, pk):
    get_object_or_404(WorkingHours, pk=pk).delete()
    messages.success(request, "Working hours removed.")
    return redirect("staff_hours")


@staff_required
@require_POST
def delete_holiday(request, pk):
    get_object_or_404(Holiday, pk=pk).delete()
    messages.success(request, "Holiday removed.")
    return redirect("staff_hours")
