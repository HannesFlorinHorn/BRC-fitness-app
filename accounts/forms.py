import hmac

from django import forms
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm

from .models import User


def normalize_code(code):
    """Case and surrounding spaces do not count, so the code is easy to type on a phone."""
    return code.strip().casefold()


class RegistrationForm(UserCreationForm):
    """Signup with the club code. Only these fields reach the new account, so
    nobody can register as staff whatever the form sends."""

    club_code = forms.CharField(
        label="Club code",
        widget=forms.TextInput(attrs={"autocomplete": "off", "autocapitalize": "none"}),
    )
    privacy_consent = forms.BooleanField(
        error_messages={"required": "Please agree to the privacy notice to register."},
    )
    # Hidden from people; simple bots fill in every field.
    website = forms.CharField(required=False)

    class Meta:
        model = User
        fields = ("email", "first_name", "last_name")
        widgets = {
            "email": forms.EmailInput(attrs={"autocomplete": "email", "autocapitalize": "none"}),
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True
        self.fields["website"].widget.attrs.update({"tabindex": "-1", "autocomplete": "off"})

    def clean_email(self):
        # Same lowercase rule as at login, so Anna@ and anna@ cannot both register.
        email = User.objects.normalize_email(self.cleaned_data["email"])
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists. Please log in.")
        return email

    def clean_club_code(self):
        code = normalize_code(self.cleaned_data["club_code"]).encode()
        expected = normalize_code(settings.REGISTRATION_CODE).encode()
        # Constant-time comparison, so response times give no hint about the code.
        if not expected or not hmac.compare_digest(code, expected):
            raise forms.ValidationError("The club code is not correct.")
        return self.cleaned_data["club_code"]

    def clean_website(self):
        if self.cleaned_data["website"]:
            raise forms.ValidationError("Registration failed. Please try again.")
        return ""
