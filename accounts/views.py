from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_not_required
from django.shortcuts import redirect, render

from .forms import RegistrationForm


class LoginView(auth_views.LoginView):
    """Django's login page, plus the "Create account" link while registration is open."""

    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        return super().get_context_data(registration_open=bool(settings.REGISTRATION_CODE), **kwargs)


@login_not_required
def landing(request):
    """The public front page. Logged-in athletes go straight to their history."""
    if request.user.is_authenticated:
        return redirect(settings.LOGIN_REDIRECT_URL)
    return render(request, "landing.html", {"registration_open": bool(settings.REGISTRATION_CODE)})


@login_not_required
def register(request):
    """New athletes sign up with the club code and are logged in at once.
    Without a REGISTRATION_CODE the page only says registration is closed.
    An invite link (/register/?code=...) fills in the code; it is checked on submit."""
    if request.user.is_authenticated:
        return redirect(settings.LOGIN_REDIRECT_URL)
    if not settings.REGISTRATION_CODE:
        return render(request, "registration/register.html", {"registration_open": False})

    form = RegistrationForm(request.POST or None, initial={"club_code": request.GET.get("code", "")})
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect(settings.LOGIN_REDIRECT_URL)
    return render(request, "registration/register.html", {"registration_open": True, "form": form})


class LogoutView(auth_views.LogoutView):
    """Logging out needs the button (a POST), so other websites cannot log
    anyone out. Opening /logout/ directly just goes back to the app."""

    http_method_names = ["get", "post", "options"]

    def get(self, request, *args, **kwargs):
        return redirect("training:history")
