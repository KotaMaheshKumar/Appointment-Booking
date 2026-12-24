from django.urls import path

from . import views

urlpatterns = [
    path("", views.available_slots, name="available_slots"),
]
