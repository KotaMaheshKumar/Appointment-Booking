import re

import pytest
from django.urls import reverse

from accounts.models import User

pytestmark = pytest.mark.django_db

PASSWORD = "a-long-test-password-42"
NEW_PASSWORD = "another-long-password-77"


@pytest.fixture
def patient():
    return User.objects.create_user(
        email="asha@example.com", password=PASSWORD, full_name="Asha Rao"
    )


def registration_data(**changes):
    data = {
        "email": "ravi@example.com",
        "full_name": "Ravi Kumar",
        "phone": "",
        "password1": PASSWORD,
        "password2": PASSWORD,
    }
    return data | changes


@pytest.mark.parametrize("name", ["home", "register", "login", "password_reset"])
def test_public_pages_load(client, name):
    assert client.get(reverse(name)).status_code == 200


def test_patient_can_register_and_is_logged_in(client):
    response = client.post(reverse("register"), registration_data())

    assert response.url == reverse("home")
    user = User.objects.get(email="ravi@example.com")
    assert not user.is_staff
    assert client.session["_auth_user_id"] == str(user.pk)


def test_duplicate_email_is_refused_in_any_case(client, patient):
    data = registration_data(email="ASHA@example.com")

    response = client.post(reverse("register"), data)

    assert response.status_code == 200
    assert "email" in response.context["form"].errors
    assert User.objects.count() == 1


def test_registration_ignores_external_next_url(client):
    data = registration_data(next="https://evil.example/")

    response = client.post(reverse("register"), data)

    assert response.url == reverse("home")


def test_wrong_password_is_refused(client, patient):
    data = {"username": patient.email, "password": "wrong"}

    response = client.post(reverse("login"), data)

    assert response.status_code == 200
    assert "_auth_user_id" not in client.session


def test_password_reset_link_works_once(client, patient, mailoutbox):
    client.post(reverse("password_reset"), {"email": patient.email})
    link = re.search(r"http://testserver(\S+)", mailoutbox[0].body).group(1)

    form_url = client.get(link).url
    data = {"new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD}
    client.post(form_url, data)

    patient.refresh_from_db()
    assert patient.check_password(NEW_PASSWORD)
    assert client.get(link).context["validlink"] is False
