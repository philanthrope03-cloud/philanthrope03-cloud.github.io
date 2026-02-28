import secrets

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from accounts.models import PasswordToken, Profile
from accounts.utils import role_required

from .forms import PatientCreateForm, PatientRecordForm, SetupPasswordEmailForm
from .models import Patient, PatientRecord


def _build_unique_username(seed: str) -> str:
    base = (seed or "patient").split("@")[0].strip() or "patient"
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


@login_required
@role_required(["ADMIN", "RECEPTION", "DOCTOR"])
def patient_list(request):
    patients = Patient.objects.all().order_by("-created_at")
    return render(request, "patients/patient_list.html", {"patients": patients})


@login_required
@role_required(["ADMIN", "RECEPTION", "DOCTOR"])
def patient_create(request):
    if request.method == "POST":
        form = PatientCreateForm(request.POST)
        if form.is_valid():
            patient = form.save()
            email = (patient.email or "").strip()
            if email:
                user = User.objects.filter(email__iexact=email).first()
                if user is None:
                    user = User.objects.create(
                        username=_build_unique_username(email),
                        email=email,
                        first_name=patient.first_name,
                        last_name=patient.last_name,
                    )
                    user.set_unusable_password()
                    user.save(update_fields=["password"])

                if not hasattr(user, "profile"):
                    Profile.objects.create(user=user, role="PATIENT")

                patient.user = user
                patient.save(update_fields=["user"])

                token = _issue_password_token(user)
                setup_link = settings.SITE_DOMAIN.rstrip("/") + reverse("accounts_set_password", args=[token])
                send_mail(
                    "Configurer votre mot de passe - HospitalCare",
                    (
                        f"Bonjour {patient.first_name},\n\n"
                        f"Votre dossier a ete cree. Configurez votre mot de passe ici:\n{setup_link}\n"
                    ),
                    getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@localhost"),
                    [email],
                )

            messages.success(
                request,
                f"Patient {patient.first_name} {patient.last_name} cree."
                + (" Un lien de configuration a ete envoye." if email else ""),
            )
            return redirect("patients:patient_list")
    else:
        form = PatientCreateForm()
    return render(request, "patients/patient_create.html", {"form": form})


@login_required
@role_required(["ADMIN", "RECEPTION", "DOCTOR"])
def patient_detail(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    appointments = patient.appointment_set.all().order_by("-appointment_date")
    return render(
        request,
        "patients/patient_detail.html",
        {
            "patient": patient,
            "appointments": appointments,
        },
    )


def setup_password_start(request):
    """Entry point for patient first password setup/reset by registered email."""
    if request.method == "POST":
        form = SetupPasswordEmailForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].strip()
            patient = Patient.objects.filter(email__iexact=email).first()

            if patient is None:
                messages.error(request, "Aucun patient trouve avec cet email. Contactez l'administration.")
            else:
                if patient.user is None:
                    patient.user = User.objects.create(
                        username=_build_unique_username(email),
                        email=email,
                        first_name=patient.first_name,
                        last_name=patient.last_name,
                    )
                    patient.user.set_unusable_password()
                    patient.user.save(update_fields=["password"])
                    patient.save(update_fields=["user"])

                if not hasattr(patient.user, "profile"):
                    Profile.objects.create(user=patient.user, role="PATIENT")

                token = _issue_password_token(patient.user)
                patient.activation_token = token
                patient.save(update_fields=["activation_token"])

                link = settings.SITE_DOMAIN.rstrip("/") + reverse("accounts_set_password", args=[token])
                send_mail(
                    "Configurer votre mot de passe - HospitalCare",
                    (
                        f"Bonjour {patient.first_name},\n\n"
                        f"Suivez ce lien pour definir votre mot de passe:\n{link}\n\n"
                        "Si vous n'avez pas demande ce lien, contactez l'administration."
                    ),
                    getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@localhost"),
                    [patient.email],
                )
                messages.info(request, "Un lien de configuration a ete envoye par e-mail.")
                return redirect("accounts_set_password", token=token)
    else:
        form = SetupPasswordEmailForm()
    return render(request, "patients/setup_password_start.html", {"form": form})


def set_password(request, token):
    # Backward-compatible endpoint: delegate to the unified accounts flow.
    return redirect("accounts_set_password", token=token)


@login_required
@role_required(["PATIENT"])
def patient_dashboard(request):
    patient = get_object_or_404(Patient, user=request.user)
    appointments = patient.appointment_set.all().order_by("-appointment_date")
    record, _ = PatientRecord.objects.get_or_create(patient=patient)

    return render(
        request,
        "patients/patient_dashboard.html",
        {
            "patient": patient,
            "appointments": appointments,
            "record": record,
        },
    )


@login_required
@role_required(["PATIENT"])
def edit_medical_info(request):
    patient = get_object_or_404(Patient, user=request.user)
    record, _ = PatientRecord.objects.get_or_create(patient=patient)

    if request.method == "POST":
        form = PatientRecordForm(request.POST, instance=record, patient=patient)
        if form.is_valid():
            form.save()
            messages.success(request, "Informations medicales enregistrees.")
            return redirect("patients:patient_dashboard")
    else:
        form = PatientRecordForm(instance=record, patient=patient)

    return render(request, "patients/medical_info.html", {"form": form, "patient": patient})
