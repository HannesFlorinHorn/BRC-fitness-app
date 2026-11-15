from datetime import timedelta

import pytest
from django.contrib.sessions.models import Session as LoginSession
from django.urls import reverse
from django.utils import timezone

from accounts.models import User

THIRTY_MINUTES = 30 * 60
SEVEN_DAYS = 7 * 24 * 60 * 60


def log_in(client, **extra):
    User.objects.create_user(email="u@example.com", password="pw", **extra)
    return client.post(reverse("login"), {"username": "u@example.com", "password": "pw"})


@pytest.mark.django_db
@pytest.mark.parametrize("is_staff, age", [(False, SEVEN_DAYS), (True, THIRTY_MINUTES)])
def test_login_lasts_seven_days_for_athletes_and_30_minutes_for_staff(client, is_staff, age):
    response = log_in(client, is_staff=is_staff)
    assert response.cookies["sessionid"]["max-age"] == age

    # Every request restarts the timer.
    response = client.get(reverse("training:history"))
    assert response.cookies["sessionid"]["max-age"] == age


@pytest.mark.django_db
def test_idle_staff_session_is_logged_out(client):
    log_in(client, is_staff=True)
    LoginSession.objects.update(expire_date=timezone.now() - timedelta(seconds=1))

    response = client.get(reverse("training:history"))
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("login"))


CODE = "oar blade harbour"


def registration(**overrides):
    data = {
        "email": "Neu@Example.com",
        "first_name": "Nina",
        "last_name": "Neu",
        "password1": "rowing-in-the-rain",
        "password2": "rowing-in-the-rain",
        "club_code": CODE,
        "privacy_consent": "on",
        "website": "",
    }
    return {**data, **overrides}


@pytest.fixture
def open_registration(settings):
    settings.REGISTRATION_CODE = CODE


@pytest.mark.django_db
def test_registration_creates_an_athlete_and_logs_them_in(client, open_registration):
    response = client.post(reverse("register"), registration(is_staff="on", is_superuser="on"))

    assert response.status_code == 302
    assert response["Location"] == reverse("training:history")
    user = User.objects.get()
    assert user.email == "neu@example.com"
    assert (user.first_name, user.last_name) == ("Nina", "Neu")
    assert user.is_active and not user.is_staff and not user.is_superuser
    assert client.get(reverse("training:history")).status_code == 200


@pytest.mark.django_db
def test_club_code_ignores_case_and_spaces(client, open_registration):
    client.post(reverse("register"), registration(club_code="  Oar Blade HARBOUR "))
    assert User.objects.count() == 1


@pytest.mark.django_db
@pytest.mark.parametrize(
    "overrides, field",
    [
        ({"club_code": "oar blade"}, "club_code"),
        ({"privacy_consent": ""}, "privacy_consent"),
        ({"first_name": ""}, "first_name"),
        ({"last_name": ""}, "last_name"),
        ({"password2": "something-else-entirely"}, "password2"),
        ({"password1": "12345678", "password2": "12345678"}, "password2"),
        ({"website": "http://spam.example"}, "website"),
    ],
)
def test_registration_is_refused(client, open_registration, overrides, field):
    response = client.post(reverse("register"), registration(**overrides))

    assert response.status_code == 200
    assert response.context["form"].errors[field]
    assert not User.objects.exists()


@pytest.mark.django_db
def test_an_email_registers_only_once_whatever_its_case(client, open_registration):
    User.objects.create_user(email="neu@example.com", password="pw")

    response = client.post(reverse("register"), registration(email="NEU@example.com "))

    assert response.context["form"].errors["email"]
    assert User.objects.count() == 1


@pytest.mark.django_db
def test_registration_is_closed_without_a_code(client, settings):
    settings.REGISTRATION_CODE = ""

    response = client.post(reverse("register"), registration(club_code=""))

    assert "Registration is closed" in response.content.decode()
    assert not User.objects.exists()
    assert reverse("register") not in client.get(reverse("login")).content.decode()


@pytest.mark.django_db
def test_login_page_links_to_registration_while_open(client, open_registration):
    assert reverse("register") in client.get(reverse("login")).content.decode()


@pytest.mark.django_db
def test_logged_in_users_skip_the_registration_page(client, open_registration):
    log_in(client)

    response = client.get(reverse("register"))

    assert response.status_code == 302
    assert response["Location"] == reverse("training:history")


@pytest.mark.django_db
def test_invite_link_fills_in_the_club_code(client, open_registration):
    response = client.get(reverse("register") + "?code=oar%20blade%20harbour")

    assert response.context["form"]["club_code"].value() == CODE
    assert f'value="{CODE}"' in response.content.decode()


@pytest.mark.django_db
def test_wrong_code_from_an_invite_link_is_still_refused(client, open_registration):
    url = reverse("register") + "?code=old-code"
    response = client.post(url, registration(club_code="old-code"))

    assert response.context["form"].errors["club_code"]
    assert not User.objects.exists()


@pytest.mark.django_db
def test_admin_lists_the_newest_accounts_first(client):
    admin = User.objects.create_superuser(email="owner@example.com", password="pw")
    User.objects.filter(pk=admin.pk).update(date_joined=timezone.now() - timedelta(days=30))
    User.objects.create_user(email="new@example.com", password="pw")
    client.force_login(admin)

    response = client.get(reverse("admin:accounts_user_changelist"))

    assert response.status_code == 200
    emails = [user.email for user in response.context["cl"].result_list]
    assert emails == ["new@example.com", "owner@example.com"]


@pytest.mark.django_db
def test_visitors_see_the_landing_page(client):
    response = client.get(reverse("landing"))

    assert response.status_code == 200
    assert reverse("login") in response.content.decode()


@pytest.mark.django_db
def test_logged_in_users_go_from_the_landing_page_to_their_history(client):
    log_in(client)

    response = client.get(reverse("landing"))

    assert response.status_code == 302
    assert response["Location"] == reverse("training:history") == "/history/"


@pytest.mark.django_db
def test_history_still_needs_a_login(client):
    response = client.get("/history/")

    assert response.status_code == 302
    assert response["Location"].startswith(reverse("login"))


@pytest.mark.django_db
def test_landing_page_has_both_sections_and_links_to_them(client):
    page = client.get(reverse("landing")).content.decode()

    for section in ("features", "install"):
        assert f'id="{section}"' in page
        assert f'href="#{section}"' in page


@pytest.mark.django_db
@pytest.mark.parametrize("code, shown", [(CODE, True), ("", False)])
def test_landing_page_offers_sign_up_only_while_registration_is_open(client, settings, code, shown):
    settings.REGISTRATION_CODE = code

    page = client.get(reverse("landing")).content.decode()

    assert (f'href="{reverse("register")}"' in page) is shown
    assert f'href="{reverse("login")}"' in page


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["landing", "login", "register", "privacy", "legal_notice"])
def test_search_engines_are_asked_not_to_list_public_pages(client, name):
    assert '<meta name="robots" content="noindex, nofollow">' in client.get(reverse(name)).content.decode()


@pytest.mark.django_db
def test_pages_offer_a_home_screen_icon(client):
    page = client.get(reverse("landing")).content.decode()
    assert '<link rel="apple-touch-icon" href="/static/img/apple-touch-icon.png">' in page


@pytest.mark.django_db
@pytest.mark.parametrize(
    "name, log_in_button, sign_up_button",
    [
        ("landing", True, True),
        ("login", False, True),
        ("register", True, False),
        ("privacy", True, True),
        ("legal_notice", True, True),
    ],
)
def test_public_pages_share_one_header_without_a_button_to_themselves(
    client, open_registration, name, log_in_button, sign_up_button
):
    page = client.get(reverse(name)).content.decode()

    assert 'class="landing-header"' in page
    assert ('class="button" href="/login/"' in page) is log_in_button
    assert ('class="button outline" href="/register/"' in page) is sign_up_button


@pytest.mark.django_db
def test_section_links_lead_back_to_the_landing_page(client):
    page = client.get(reverse("login")).content.decode()

    assert 'href="/#features"' in page
    assert 'href="/#install"' in page


@pytest.mark.django_db
def test_logged_in_athletes_keep_the_app_header_on_legal_pages(client):
    log_in(client)

    page = client.get(reverse("privacy")).content.decode()

    assert 'class="topbar"' in page
    assert 'class="landing-header"' not in page


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["privacy", "legal_notice"])
def test_legal_pages_lead_back_to_the_landing_page(client, name):
    page = client.get(reverse(name)).content.decode()
    assert f'<a class="button secondary" href="{reverse("landing")}">Zurück</a>' in page


@pytest.mark.django_db
@pytest.mark.parametrize("is_staff, hint", [(False, True), (True, False)])
def test_empty_history_points_athletes_to_the_session_button(client, is_staff, hint):
    log_in(client, is_staff=is_staff)

    page = client.get(reverse("training:history")).content.decode()

    assert "No sessions yet." in page
    assert ("tap <strong>Session</strong> at the bottom of the screen" in page) is hint
