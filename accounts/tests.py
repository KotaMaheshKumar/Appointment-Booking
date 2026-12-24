import pytest
from django.contrib.auth import authenticate
from django.urls import reverse

from accounts.models import User

pytestmark = pytest.mark.django_db

PASSWORD = "a-long-test-password-42"


@pytest.fixture
def patient():
    return User.objects.create_user(
        email="Asha@Example.com", password=PASSWORD, full_name="Asha Rao"
    )


def test_email_is_stored_in_lowercase(patient):
    assert patient.email == "asha@example.com"


def test_login_ignores_email_case(patient, rf):
    request = rf.post("/")

    assert (
        authenticate(request, username="ASHA@example.com", password=PASSWORD) == patient
    )


def test_wrong_password_is_refused(patient, rf):
    request = rf.post("/")

    assert authenticate(request, username=patient.email, password="wrong") is None


def test_email_is_required():
    with pytest.raises(ValueError):
        User.objects.create_user(email="", password=PASSWORD)


def test_admin_can_add_a_user(admin_client):
    response = admin_client.post(
        reverse("admin:accounts_user_add"),
        {
            "email": "ravi@example.com",
            "full_name": "Ravi Kumar",
            "password1": PASSWORD,
            "password2": PASSWORD,
        },
    )
    assert response.status_code == 302
    assert User.objects.get(email="ravi@example.com").check_password(PASSWORD)
