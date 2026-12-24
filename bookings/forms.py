from django import forms
from django.core.validators import RegexValidator
from django.utils import timezone

from .models import Holiday, WorkingHours

phone_validator = RegexValidator(
    r"^\+?[0-9 ]{7,15}$", "Enter a phone number using digits and spaces."
)


class WalkInForm(forms.Form):
    """Staff booking for a patient who phoned or walked in."""

    start = forms.ChoiceField(label="Time")
    name = forms.CharField(label="Patient name", max_length=150)
    phone = forms.CharField(max_length=20, validators=[phone_validator])

    def __init__(self, *args, slots, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["start"].choices = [
            (slot.isoformat(), timezone.localtime(slot).strftime("%I:%M %p"))
            for slot in slots
        ]


class WorkingHoursForm(forms.ModelForm):
    class Meta:
        model = WorkingHours
        fields = ("weekday", "start_time", "end_time")
        widgets = {
            "start_time": forms.TimeInput(attrs={"type": "time"}),
            "end_time": forms.TimeInput(attrs={"type": "time"}),
        }


class HolidayForm(forms.ModelForm):
    class Meta:
        model = Holiday
        fields = ("date", "reason")
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}

    def clean_date(self):
        day = self.cleaned_data["date"]
        if day < timezone.localdate():
            raise forms.ValidationError("Choose today or a later date.")
        return day
