from django.contrib import admin

from .models import Appointment, Holiday, WorkingHours


@admin.register(WorkingHours)
class WorkingHoursAdmin(admin.ModelAdmin):
    list_display = ("weekday", "start_time", "end_time")
    list_filter = ("weekday",)


@admin.register(Holiday)
class HolidayAdmin(admin.ModelAdmin):
    list_display = ("date", "reason")


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("start_at", "patient", "walk_in_name", "status")
    list_filter = ("status",)
    date_hierarchy = "start_at"
    readonly_fields = ("created_by", "created_at", "reminder_sent_at")

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
