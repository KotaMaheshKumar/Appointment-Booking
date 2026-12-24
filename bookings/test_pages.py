from datetime import datetime

from django.urls import reverse
from django.utils import timezone

from bookings.views import group_by_part_of_day


def at(hour):
    return timezone.make_aware(datetime(2030, 1, 7, hour))


def test_slots_are_grouped_by_part_of_day():
    groups = group_by_part_of_day([at(9), at(12), at(17)])

    assert groups == [
        ("Morning", [at(9)]),
        ("Afternoon", [at(12)]),
        ("Evening", [at(17)]),
    ]


def test_clinic_name_comes_from_settings(client, db, settings):
    settings.CLINIC_NAME = "Test Clinic"

    assert "Test Clinic" in client.get(reverse("home")).content.decode()


def test_missing_page_uses_our_404(client, db):
    response = client.get("/no-such-page/")

    assert response.status_code == 404
    assert "Page not found" in response.content.decode()
