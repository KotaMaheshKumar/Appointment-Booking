import pytest
from django.urls import reverse

from bookings.test_booking import make_patient
from config.net import client_ip

pytestmark = pytest.mark.django_db

PASSWORD = "a-long-test-password-42"


@pytest.mark.parametrize(
    "url_name, field", [("login", "username"), ("api_token", "email")]
)
def test_login_locks_after_repeated_failures(client, url_name, field):
    make_patient("asha@example.com")
    url = reverse(url_name)
    for email in ["asha@example.com", "ASHA@example.com"] * 3:
        client.post(url, {field: email, "password": "wrong"})

    response = client.post(url, {field: "asha@example.com", "password": PASSWORD})

    assert response.status_code in (401, 429)
    assert "_auth_user_id" not in client.session


@pytest.mark.parametrize("url_name", ["register", "password_reset"])
def test_forms_are_rate_limited(client, url_name):
    codes = [client.post(reverse(url_name)).status_code for _ in range(11)]

    assert codes[-1] == 429


def test_pages_send_a_content_security_policy(client):
    policy = client.get(reverse("home"))["Content-Security-Policy"]

    assert "default-src 'self'" in policy


def test_proxy_header_is_ignored_unless_configured(rf, settings):
    request = rf.get("/", HTTP_X_FORWARDED_FOR="1.2.3.4", REMOTE_ADDR="10.0.0.1")

    settings.TRUSTED_PROXY_COUNT = 0
    assert client_ip(request) == "10.0.0.1"

    settings.TRUSTED_PROXY_COUNT = 1
    assert client_ip(request) == "1.2.3.4"
