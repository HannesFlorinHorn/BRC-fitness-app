from django.urls import path

from . import api

# The namespace tells accounts/login_required.py to answer 403 JSON instead of redirecting.
app_name = "api"

urlpatterns = [
    # Who is logged in and their open session GET
    path("me/", api.MeView.as_view(), name="me"),
    # History: open session and finished sessions GET
    path("sessions/", api.SessionListView.as_view(), name="sessions"),
    # One session with its exercises and sets, finished or running GET
    path("sessions/<uuid:pk>/", api.SessionDetailView.as_view(), name="session"),
]
