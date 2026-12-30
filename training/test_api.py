"""The JSON API for the React app (ROADMAP 2.2)."""

import uuid
from datetime import timedelta

import pytest
from django.test import Client
from django.urls import reverse
from django.urls.converters import UUIDConverter
from django.utils import timezone
from rest_framework.permissions import AllowAny

from accounts.models import User
from training import api, api_urls
from training.models import Session
from training.services import start_session

METHODS = ["get", "post", "put", "patch", "delete"]


@pytest.fixture
def athlete_a():
    return User.objects.create_user(email="a@example.com", password="pw")


@pytest.fixture
def client_a(client, athlete_a):
    client.force_login(athlete_a)
    return client


def every_api_url():
    """Every address in training/api_urls.py, with made-up ids filled in."""
    for pattern in api_urls.urlpatterns:
        converters = pattern.pattern.converters
        assert all(isinstance(c, UUIDConverter) for c in converters.values()), (
            f"{pattern.name}: teach every_api_url() how to fill in this kind of id"
        )
        yield reverse(f"api:{pattern.name}", kwargs={name: uuid.uuid4() for name in converters})


def assert_refused_by_login_middleware(response):
    # "Not logged in." comes from accounts/login_required.py (first lock);
    # DRF's IsAuthenticated (second lock) words it differently.
    assert response.status_code == 403
    assert response["Content-Type"] == "application/json"
    assert response.json() == {"detail": "Not logged in."}
    assert "no-store" in response["Cache-Control"]


@pytest.mark.django_db
@pytest.mark.parametrize("method", METHODS)
def test_every_api_address_refuses_visitors_who_are_not_logged_in(client, method):
    urls = list(every_api_url())
    assert urls
    for url in urls:
        assert_refused_by_login_middleware(getattr(client, method)(url))


def test_every_api_view_uses_the_shared_base():
    # The base adds no-store to every answer.
    for pattern in api_urls.urlpatterns:
        assert issubclass(pattern.callback.cls, api.ApiView), pattern.name


@pytest.mark.django_db
def test_login_middleware_refuses_even_if_a_view_forgets_its_permission(client, monkeypatch):
    # First lock alone: the view lets everyone in, the middleware still refuses.
    monkeypatch.setattr(api.MeView, "permission_classes", [AllowAny])
    assert_refused_by_login_middleware(client.get(reverse("api:me")))


@pytest.mark.django_db
def test_view_permission_refuses_even_without_the_login_middleware(client, settings):
    # Second lock alone: without the middleware, IsAuthenticated still refuses.
    settings.MIDDLEWARE = [m for m in settings.MIDDLEWARE if not m.endswith("LoginRequiredMiddleware")]
    response = client.get(reverse("api:me"))
    assert response.status_code == 403
    assert response.json()["detail"] == "Authentication credentials were not provided."
    assert "no-store" in response["Cache-Control"]


@pytest.mark.django_db
def test_pages_still_redirect_to_the_login_page(client):
    response = client.get(reverse("training:history"))
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("login"))


@pytest.mark.django_db
def test_me_without_open_session(client_a):
    response = client_a.get(reverse("api:me"))
    assert response.status_code == 200
    assert response.json() == {"email": "a@example.com", "is_staff": False, "open_session": None}
    assert "no-store" in response["Cache-Control"]


@pytest.mark.django_db
def test_me_names_the_open_session(client_a, athlete_a):
    session = start_session(athlete_a)
    assert client_a.get(reverse("api:me")).json()["open_session"] == str(session.pk)


@pytest.mark.django_db
def test_me_finishes_a_session_past_26_hours(client_a, athlete_a):
    session = start_session(athlete_a)
    Session.objects.filter(pk=session.pk).update(created_at=timezone.now() - timedelta(hours=26, minutes=1))
    assert client_a.get(reverse("api:me")).json()["open_session"] is None


@pytest.mark.django_db
def test_me_marks_staff_accounts(client):
    client.force_login(User.objects.create_user(email="coach@example.com", password="pw", is_staff=True))
    assert client.get(reverse("api:me")).json()["is_staff"] is True


@pytest.mark.django_db
def test_api_keeps_csrf_checks_for_logged_in_athletes(athlete_a):
    client = Client(enforce_csrf_checks=True)
    client.force_login(athlete_a)
    response = client.post(reverse("api:me"), {}, content_type="application/json")
    assert response.status_code == 403
    assert "CSRF" in response.json()["detail"]
