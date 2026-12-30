"""The JSON API for the React app (ROADMAP 2.2)."""

import uuid
from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.urls.converters import UUIDConverter
from django.utils import timezone
from rest_framework.permissions import AllowAny

from accounts.models import User
from training import api, api_urls
from training.models import Category, Exercise, Session
from training.services import add_exercise, add_set, finish_session, mark_done, start_session

METHODS = ["get", "post", "put", "patch", "delete"]


@pytest.fixture
def athlete_a():
    return User.objects.create_user(email="a@example.com", password="pw")


@pytest.fixture
def athlete_b():
    return User.objects.create_user(email="b@example.com", password="pw")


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


# History: GET /api/sessions/


@pytest.fixture
def squats():
    # No Methode, so the tests get no warm-ups or suggestions.
    return Exercise.objects.create(name="Box squats", category=Category.objects.get(name="legs"))


@pytest.fixture
def curls():
    return Exercise.objects.create(name="Cable curls", category=Category.objects.get(name="arms"))


@pytest.fixture
def planks():
    return Exercise.objects.create(
        name="Side planks", category=Category.objects.get(name="core"), tracking=Exercise.Tracking.CHECK
    )


def logged(athlete, *exercises, sets=1, finish=True, **start):
    session = start_session(athlete, **start)
    for exercise in exercises:
        logged_exercise = add_exercise(session, exercise)
        if exercise.tracking == Exercise.Tracking.CHECK:
            mark_done(logged_exercise)
            continue
        for _ in range(sets):
            add_set(logged_exercise, Decimal("60"), 8)
    if finish:
        finish_session(session)
    return session


def history(client):
    response = client.get(reverse("api:sessions"))
    assert response.status_code == 200
    assert "no-store" in response["Cache-Control"]
    return response.json()


@pytest.mark.django_db
def test_history_is_empty_at_first(client_a):
    assert history(client_a) == {"open_session": None, "sessions": []}


@pytest.mark.django_db
def test_history_lists_finished_sessions_with_label_and_counts(client_a, athlete_a, squats, curls, planks):
    session = logged(athlete_a, squats, curls, planks, sets=3)
    assert history(client_a)["sessions"] == [
        {
            "id": str(session.pk),
            "date": session.date.isoformat(),
            "label": "Legs · Arms · Core",
            "is_deload": False,
            "exercise_count": 3,
            "set_count": 6,
        }
    ]


@pytest.mark.django_db
def test_history_shows_the_open_session_apart(client_a, athlete_a, squats):
    finished = logged(athlete_a, squats)
    running = logged(athlete_a, squats, finish=False)
    data = history(client_a)
    assert data["open_session"] == {
        "id": str(running.pk),
        "date": running.date.isoformat(),
        "label": "Legs",
        "is_deload": False,
    }
    assert [s["id"] for s in data["sessions"]] == [str(finished.pk)]


@pytest.mark.django_db
def test_history_marks_deload_sessions(client_a, athlete_a, squats):
    session = logged(athlete_a, squats, finish=False)
    Session.objects.filter(pk=session.pk).update(is_deload=True)
    assert history(client_a)["open_session"]["is_deload"] is True

    finish_session(session)
    assert history(client_a)["sessions"][0]["is_deload"] is True


@pytest.mark.django_db
def test_history_lists_newest_training_date_first(client_a, athlete_a, squats):
    today = timezone.localdate()
    yesterday = logged(athlete_a, squats, date=today - timedelta(days=1))
    earlier_today = logged(athlete_a, squats, date=today)
    later_today = logged(athlete_a, squats, date=today)
    # Logged last, but trained three days ago.
    three_days_ago = logged(athlete_a, squats, date=today - timedelta(days=3))

    ids = [s["id"] for s in history(client_a)["sessions"]]
    assert ids == [str(s.pk) for s in (later_today, earlier_today, yesterday, three_days_ago)]


@pytest.mark.django_db
def test_history_finishes_a_session_past_26_hours(client_a, athlete_a, squats):
    session = logged(athlete_a, squats, finish=False)
    Session.objects.filter(pk=session.pk).update(created_at=timezone.now() - timedelta(hours=26, minutes=1))
    data = history(client_a)
    assert data["open_session"] is None
    assert [s["id"] for s in data["sessions"]] == [str(session.pk)]


@pytest.mark.django_db
def test_athlete_cannot_see_another_athletes_history(client_a, athlete_b, squats):
    logged(athlete_b, squats)
    logged(athlete_b, squats, finish=False)
    assert history(client_a) == {"open_session": None, "sessions": []}


@pytest.mark.django_db
def test_staff_accounts_get_an_empty_history(client, athlete_a, squats):
    logged(athlete_a, squats)
    client.force_login(User.objects.create_user(email="coach@example.com", password="pw", is_staff=True))
    assert history(client) == {"open_session": None, "sessions": []}


@pytest.mark.django_db
def test_history_query_count_does_not_grow_with_the_sessions(client_a, athlete_a, squats, curls):
    def queries():
        with CaptureQueriesContext(connection) as captured:
            history(client_a)
        return len(captured)

    logged(athlete_a, squats, curls)
    logged(athlete_a, squats, curls, finish=False)
    few = queries()

    open_session = Session.objects.get(athlete=athlete_a, finished_at__isnull=True)
    finish_session(open_session)
    for _ in range(9):
        logged(athlete_a, squats, curls, sets=2)
    logged(athlete_a, curls, squats, finish=False)
    assert queries() == few
