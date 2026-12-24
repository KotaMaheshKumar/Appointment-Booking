from django.urls import path

from . import views

urlpatterns = [
    path("", views.available_slots, name="available_slots"),
    path("confirm/", views.confirm_booking, name="confirm_booking"),
    path("mine/", views.my_appointments, name="my_appointments"),
    path("<int:pk>/cancel/", views.cancel_appointment, name="cancel_appointment"),
]
