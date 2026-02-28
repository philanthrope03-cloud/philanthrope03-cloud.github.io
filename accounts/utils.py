from functools import wraps

from django.core.exceptions import PermissionDenied


def user_is_admin(user):
    return hasattr(user, "profile") and user.profile.role == "ADMIN"


def user_is_doctor(user):
    return hasattr(user, "profile") and user.profile.role == "DOCTOR"


def user_is_reception(user):
    return hasattr(user, "profile") and user.profile.role == "RECEPTION"


def user_is_patient(user):
    return hasattr(user, "profile") and user.profile.role == "PATIENT"


def role_required(allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                raise PermissionDenied
            if not hasattr(request.user, "profile"):
                raise PermissionDenied
            if request.user.profile.role not in allowed_roles:
                raise PermissionDenied
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator
