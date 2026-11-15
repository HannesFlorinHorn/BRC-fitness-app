from django.conf import settings


def registration(request):
    """Whether registration is open, for the Sign up buttons on every public page."""
    return {"registration_open": bool(settings.REGISTRATION_CODE)}
