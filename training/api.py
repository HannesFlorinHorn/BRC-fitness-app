"""JSON API for the React app (ROADMAP 2.2).

The views here only check, translate and answer: the work stays in
services.py and methode.py, as for the pages. Every query filters by
request.user, like the pages (CLAUDE.md, Roles and permissions).
"""

from django.shortcuts import get_object_or_404
from django.utils.cache import add_never_cache_headers
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .models import Session
from .serializers import HistorySessionSerializer, OpenSessionSerializer, SessionDetailSerializer


class ApiView(APIView):
    """Base of every API view. Login and permissions come from REST_FRAMEWORK
    in settings (session cookie only, IsAuthenticated). Answers are private
    training data, so browsers and proxies must not store them."""

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        add_never_cache_headers(response)
        return response


class MeView(ApiView):
    """Who is logged in, and their running session. React calls it on start.
    Like the history page, it finishes a session past the 26-hour limit."""

    def get(self, request):
        user = request.user
        open_session = services.get_open_session(user)
        return Response(
            {
                "email": user.email,
                "is_staff": user.is_staff,
                "open_session": open_session.pk if open_session else None,
            }
        )


class SessionListView(ApiView):
    """The history: the open session (or null) and the finished sessions,
    newest first. React formats the dates and groups them by month."""

    def get(self, request):
        open_session, sessions = services.history(request.user)
        return Response(
            {
                "open_session": OpenSessionSerializer(open_session).data if open_session else None,
                "sessions": HistorySessionSerializer(sessions, many=True).data,
            }
        )


class SessionDetailView(ApiView):
    """One of the athlete's own sessions, finished or still running
    (is_finished tells which). Another athlete's id answers 404, exactly
    like an id that does not exist."""

    def get(self, request, pk):
        # The 26-hour rule first, so a forgotten session comes back finished
        # (or, with nothing logged, discarded: then 404).
        services.get_open_session(request.user)
        session = get_object_or_404(Session, pk=pk, athlete=request.user)
        services.load_details(session)
        return Response(SessionDetailSerializer(session).data)
