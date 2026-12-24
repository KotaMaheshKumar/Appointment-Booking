from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    path("auth/register", views.RegisterView.as_view(), name="api_register"),
    path("auth/token", views.LoginView.as_view(), name="api_token"),
    path("auth/token/refresh", TokenRefreshView.as_view(), name="api_token_refresh"),
    path(
        "auth/password-reset",
        views.PasswordResetView.as_view(),
        name="api_password_reset",
    ),
    path("slots", views.SlotsView.as_view(), name="api_slots"),
    path("appointments", views.AppointmentListView.as_view(), name="api_appointments"),
    path(
        "appointments/<int:pk>/cancel",
        views.CancelAppointmentView.as_view(),
        name="api_cancel",
    ),
]
