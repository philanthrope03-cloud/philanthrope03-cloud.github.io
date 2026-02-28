import secrets

from django.contrib import admin
from django.contrib.auth.models import User

from accounts.models import PasswordToken, Profile

from .models import Patient, PatientRecord


def _build_unique_username(seed: str) -> str:
    base = (seed or "patient").split("@")[0].strip() or "patient"
    username = base
    suffix = 1
    while User.objects.filter(username=username).exists():
        username = f"{base}{suffix}"
        suffix += 1
    return username


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = (
        "first_name",
        "last_name",
        "email",
        "phone",
        "gender",
        "blood_type",
        "treating_doctor",
        "consent_to_share_data",
        "has_account",
    )
    list_filter = ("gender", "blood_type", "consent_to_share_data", "treating_doctor")
    search_fields = ("first_name", "last_name", "email", "national_id")
    readonly_fields = ("activation_token", "user", "created_at")

    def has_account(self, obj):
        return obj.user is not None

    has_account.boolean = True
    has_account.short_description = "Compte actif"

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

        if not obj.email:
            return

        if obj.user is None:
            user = User.objects.filter(email__iexact=obj.email).first()
            if user is None:
                user = User.objects.create(
                    username=_build_unique_username(obj.email),
                    email=obj.email,
                    first_name=obj.first_name,
                    last_name=obj.last_name,
                )
                user.set_unusable_password()
                user.save(update_fields=["password"])
            obj.user = user

        if not hasattr(obj.user, "profile"):
            Profile.objects.create(user=obj.user, role="PATIENT")

        PasswordToken.objects.filter(user=obj.user).delete()
        token = secrets.token_urlsafe(32)
        PasswordToken.objects.create(user=obj.user, token=token)
        obj.activation_token = token
        obj.save(update_fields=["user", "activation_token"])


@admin.register(PatientRecord)
class PatientRecordAdmin(admin.ModelAdmin):
    list_display = (
        "patient",
        "urgent",
        "share_sensitive_with_treating_doctor",
        "updated_at",
    )
    list_filter = ("urgent", "share_sensitive_with_treating_doctor", "updated_at")
    search_fields = ("patient__first_name", "patient__last_name", "patient__email")
    readonly_fields = ("updated_at",)
