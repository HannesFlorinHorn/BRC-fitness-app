"""Every address needs a login, pages and API alike (first of two locks).

Django's LoginRequiredMiddleware redirects visitors who are not logged in to
the login page. For the API (ROADMAP 2.2) a redirect would hand the React app
the login page's HTML as "data", so API addresses answer 403 JSON instead and
React sends the browser to the Django login page itself.

Django REST Framework marks all its views as "no login required" for this
middleware (it expects IsAuthenticated to do the job alone), so API addresses
ignore that mark here. IsAuthenticated, the default permission of every API
view (REST_FRAMEWORK in settings), is the second lock. Each lock refuses on
its own, so a mistake in one of them does not open the API.
"""

from django.contrib.auth.middleware import LoginRequiredMiddleware as DjangoLoginRequiredMiddleware
from django.http import JsonResponse
from django.utils.cache import add_never_cache_headers

API_NAMESPACE = "api"


def is_api_request(request):
    match = getattr(request, "resolver_match", None)
    return match is not None and API_NAMESPACE in match.namespaces


def not_logged_in():
    response = JsonResponse({"detail": "Not logged in."}, status=403)
    add_never_cache_headers(response)
    return response


class LoginRequiredMiddleware(DjangoLoginRequiredMiddleware):
    def process_view(self, request, view_func, view_args, view_kwargs):
        if is_api_request(request) and not request.user.is_authenticated:
            return not_logged_in()
        return super().process_view(request, view_func, view_args, view_kwargs)
