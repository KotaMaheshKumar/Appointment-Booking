from django.contrib.auth.forms import UserCreationForm

from .models import User


class RegisterForm(UserCreationForm):
    """Sign-up form for patients."""

    class Meta:
        model = User
        fields = ("email", "full_name", "phone")
