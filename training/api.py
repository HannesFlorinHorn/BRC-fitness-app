"""JSON API for the React app (ROADMAP 2.2).

The views here only check, translate and answer: the work stays in
services.py and methode.py, as for the pages. Every query filters by
request.user, like the pages (CLAUDE.md, Roles and permissions).
"""

from django.utils.cache import add_never_cache_headers
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .serializers import HistorySessionSerializer, OpenSessionSerializer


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
