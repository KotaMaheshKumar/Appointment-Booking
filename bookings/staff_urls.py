from django.urls import path

from . import staff_views as views

urlpatterns = [
    path("", views.schedule, name="staff_schedule"),
    path("new/", views.new_booking, name="staff_new_booking"),
    path("cancel/<int:pk>/", views.cancel_booking, name="staff_cancel"),
    path("hours/", views.hours, name="staff_hours"),
    path("hours/<int:pk>/delete/", views.delete_hours, name="delete_hours"),
    path("holidays/<int:pk>/delete/", views.delete_holiday, name="delete_holiday"),
]
