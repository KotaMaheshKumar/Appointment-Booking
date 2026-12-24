from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

urlpatterns = [
    path("", TemplateView.as_view(template_name="home.html"), name="home"),
    path("book/", include("bookings.urls")),
    path("accounts/", include("accounts.urls")),
    path("staff/", include("bookings.staff_urls")),
    path("api/v1/", include("api.urls")),
    path("admin/", admin.site.urls),
]
