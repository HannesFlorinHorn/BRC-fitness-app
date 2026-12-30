from django.contrib import admin
from django.contrib.auth.decorators import login_not_required
from django.urls import include, path
from django.views.generic import TemplateView

from accounts.views import LoginView, LogoutView, landing, register

urlpatterns = [
    path("", landing, name="landing"),
    path("admin/", admin.site.urls),
    path("login/", LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("register/", register, name="register"),
    # Legal pages, readable without logging in; linked from the login page.
    path("legal/", login_not_required(TemplateView.as_view(template_name="legal/notice.html")), name="legal_notice"),
    path("privacy/", login_not_required(TemplateView.as_view(template_name="legal/privacy.html")), name="privacy"),
    # JSON API for the React app (ROADMAP 2.2).
    path("api/", include("training.api_urls")),
    # Every page that has to do with training.
    path("", include("training.urls")),
]
