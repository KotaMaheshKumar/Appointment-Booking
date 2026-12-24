from django.core.exceptions import ValidationError
from django.db import models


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
