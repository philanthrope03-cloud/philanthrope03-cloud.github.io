import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from doctors.models import Doctor
from patients.forms import SetPasswordForm, SetupPasswordEmailForm
from patients.models import Patient

from .models import AuditLog, PasswordToken, Profile
from .utils import user_is_admin, user_is_doctor, user_is_patient, user_is_reception


class _DisplayUser:
    def __init__(self, first_name: str, last_name: str):
        self.first_name = first_name
        self.last_name = last_name


def _build_unique_username(seed: str) -> str:
    base = (seed or "user").split("@")[0].strip() or "user"
    username = base
    suffix = 1
    while User.objects.filter(username=username).exists():
        username = f"{base}{suffix}"
        suffix += 1
    return username


def _issue_password_token(user: User) -> str:
    PasswordToken.objects.filter(user=user).delete()
    token = secrets.token_urlsafe(32)
    PasswordToken.objects.create(user=user, token=token)
    return token


def _ensure_profile(user: User, patient: Patient | None = None, doctor: Doctor | None = None) -> None:
    if hasattr(user, "profile"):
        return

    role = "PATIENT"
    if user.is_superuser:
        role = "ADMIN"
    elif doctor is not None:
        role = "DOCTOR"
    elif patient is not None:
        role = "PATIENT"
    elif user.is_staff:
        role = "RECEPTION"
    Profile.objects.create(user=user, role=role)


@login_required
def dashboard(request):
    user = request.user
    if user_is_admin(user):
        personnel = Profile.objects.exclude(role="PATIENT").select_related("user")
        patients = Patient.objects.select_related("user", "treating_doctor", "record").all()
        sensitive_shared_count = sum(
            1 for p in patients if getattr(getattr(p, "record", None), "share_sensitive_with_treating_doctor", False)
        )
        sensitive_access_logs = list(
            AuditLog.objects.filter(object_type="patient_sensitive_record").select_related("actor")[:30]
        )
        sensitive_access_granted_count = sum(
            1 for log in sensitive_access_logs if bool((log.details or {}).get("access_granted"))
        )
        sensitive_access_denied_count = len(sensitive_access_logs) - sensitive_access_granted_count
        stats = {
            "total_users": User.objects.count(),
            "total_personnel": personnel.count(),
            "total_patients": patients.count(),
            "sensitive_shared_count": sensitive_shared_count,
            "sensitive_access_events": len(sensitive_access_logs),
            "sensitive_access_granted_count": sensitive_access_granted_count,
            "sensitive_access_denied_count": sensitive_access_denied_count,
        }
        return render(
            request,
            "accounts/admin_dashboard.html",
            {
                "personnel": personnel,
                "patients": patients,
                "sensitive_access_logs": sensitive_access_logs,
                "stats": stats,
            },
        )
    if user_is_doctor(user):
        return redirect("doctors:doctor_dashboard")
    if user_is_reception(user):
        return redirect("patients:patient_list")
    if user_is_patient(user):
        return redirect("patients:patient_dashboard")
    return render(request, "accounts/dashboard.html", {"role": "Utilisateur"})


@login_required
def redirect_after_login(request):
    return dashboard(request)


def setup_password_start(request):
    """Generic setup/reset entry point for users created by admins."""
    if request.method == "POST":
        form = SetupPasswordEmailForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].strip()
            user = User.objects.filter(email__iexact=email).first()
            if user is None:
                user = User.objects.filter(username__iexact=email).first()

            patient = None
            doctor = None

            if user is None:
                patient = Patient.objects.filter(email__iexact=email).first()
                if patient is not None:
                    if patient.user is None:
                        patient.user = User.objects.create(
                            username=_build_unique_username(email),
                            email=email,
                            first_name=patient.first_name,
                            last_name=patient.last_name,
                        )
                        patient.save(update_fields=["user"])
                    user = patient.user

            if user is None:
                doctor = Doctor.objects.filter(email__iexact=email).first()
                if doctor is not None:
                    if doctor.user is None:
                        doctor.user = User.objects.create(
                            username=_build_unique_username(email),
                            email=email,
                            first_name=doctor.first_name,
                            last_name=doctor.last_name,
                        )
                        doctor.save(update_fields=["user"])
                    user = doctor.user

            if user is None:
                messages.error(request, "Aucun utilisateur trouve avec cet email. Contactez l'administration.")
            else:
                _ensure_profile(user, patient=patient, doctor=doctor)
                token = _issue_password_token(user)
                link = settings.SITE_DOMAIN.rstrip("/") + reverse("accounts_set_password", args=[token])
                subject = "Configurer votre mot de passe - HospitalCare"
                body = (
                    f"Bonjour {user.first_name or user.username},\n\n"
                    f"Suivez ce lien pour definir votre mot de passe:\n{link}\n\n"
                    "Si vous n'avez pas demande ce lien, ignorez ce message."
                )
                recipient = user.email or email
                send_mail(
                    subject,
                    body,
                    getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@localhost"),
                    [recipient],
                )
                messages.info(request, "Un lien de configuration a ete envoye par e-mail.")
                return redirect("accounts_set_password", token=token)
    else:
        form = SetupPasswordEmailForm()
    return render(request, "patients/setup_password_start.html", {"form": form})


def set_password(request, token):
    """Set password from a PasswordToken or legacy patient activation token."""
    user = None
    patient = None
    password_token = PasswordToken.objects.filter(token=token).select_related("user").first()

    if password_token is not None:
        ttl_hours = int(getattr(settings, "PASSWORD_TOKEN_TTL_HOURS", 24))
        expires_at = password_token.created_at + timedelta(hours=ttl_hours)
        if timezone.now() > expires_at:
            password_token.delete()
            messages.error(request, "Lien expire. Demandez un nouveau lien de configuration.")
            return redirect("accounts_setup_password")
        user = password_token.user
    else:
        patient = Patient.objects.filter(activation_token=token).select_related("user").first()
        user = patient.user if patient else None

    if user is None:
        messages.error(request, "Lien invalide ou expire.")
        return redirect("login")

    if request.method == "POST":
        form = SetPasswordForm(request.POST)
        if form.is_valid():
            user.set_password(form.cleaned_data["password1"])
            user.save(update_fields=["password"])
            PasswordToken.objects.filter(user=user).delete()
            if patient:
                patient.activation_token = None
                patient.save(update_fields=["activation_token"])
            messages.success(request, "Mot de passe defini avec succes. Vous pouvez maintenant vous connecter.")
            return redirect("login")
    else:
        form = SetPasswordForm()

    display_user = patient or _DisplayUser(user.first_name, user.last_name)
    return render(request, "patients/set_password.html", {"form": form, "patient": display_user})
