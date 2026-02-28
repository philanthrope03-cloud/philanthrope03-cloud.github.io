from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q

UserModel = get_user_model()


class EmailOrUsernameBackend(ModelBackend):
    """Authenticate using either the username or the email (case-insensitive for email)."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        user = None
        # Try default behaviour first (username)
        user = super().authenticate(request, username=username, password=password, **kwargs)
        if user:
            return user

        if username is None or password is None:
            return None

        User = UserModel
        try:
            # lookup by email (case-insensitive)
            user_obj = User.objects.get(Q(email__iexact=username))
        except User.DoesNotExist:
            return None

        if user_obj.check_password(password):
            return user_obj
        return None

    def get_user(self, user_id):
        return super().get_user(user_id)
