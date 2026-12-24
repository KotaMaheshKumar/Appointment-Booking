from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import (
    DateTimeRangeField,
    RangeBoundary,
    RangeOperators,
)
from django.core.exceptions import ValidationError
from django.db import models

OVERLAP_CONSTRAINT = "appointment_no_overlap"


class TsTzRange(models.Func):
    """PostgreSQL time range, used to detect overlapping appointments."""

    function = "TSTZRANGE"
    output_field = DateTimeRangeField()


class WorkingHours(models.Model):
    """One opening period, for example Monday 09:00 to 13:00."""

    class Weekday(models.IntegerChoices):
        MONDAY = 0
        TUESDAY = 1
        WEDNESDAY = 2
        THURSDAY = 3
        FRIDAY = 4
        SATURDAY = 5
        SUNDAY = 6

    weekday = models.IntegerField(choices=Weekday)
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        ordering = ("weekday", "start_time")
        verbose_name_plural = "working hours"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F("start_time")),
                name="working_hours_end_after_start",
            )
        ]

    def __str__(self):
        day = self.get_weekday_display()
        return f"{day} {self.start_time:%H:%M}-{self.end_time:%H:%M}"

    def clean(self):
        if None in (self.weekday, self.start_time, self.end_time):
            return
        overlapping = WorkingHours.objects.filter(
            weekday=self.weekday,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time,
        ).exclude(pk=self.pk)
        if overlapping.exists():
            raise ValidationError("These hours overlap another period on that day.")


class Holiday(models.Model):
    date = models.DateField(unique=True)
    reason = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ("date",)

    def __str__(self):
        return f"{self.date} {self.reason}".strip()


class Appointment(models.Model):
    class Status(models.TextChoices):
        BOOKED = "booked"
        CANCELLED = "cancelled"

    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="appointments",
    )
    walk_in_name = models.CharField(max_length=150, blank=True)
    walk_in_phone = models.CharField(max_length=20, blank=True)
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()
    status = models.CharField(max_length=10, choices=Status, default=Status.BOOKED)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("start_at",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_at__gt=models.F("start_at")),
                name="appointment_end_after_start",
            ),
            models.CheckConstraint(
                condition=models.Q(patient__isnull=False)
                | (~models.Q(walk_in_name="") & ~models.Q(walk_in_phone="")),
                name="appointment_has_a_person",
                violation_error_message="Choose a patient, or give a name and phone.",
            ),
            ExclusionConstraint(
                name=OVERLAP_CONSTRAINT,
                expressions=[
                    (
                        TsTzRange("start_at", "end_at", RangeBoundary()),
                        RangeOperators.OVERLAPS,
                    )
                ],
                condition=models.Q(status="booked"),
                violation_error_message="This time overlaps another appointment.",
            ),
        ]

    def __str__(self):
        who = self.patient or self.walk_in_name
        return f"{self.start_at:%Y-%m-%d %H:%M} UTC, {who}"
