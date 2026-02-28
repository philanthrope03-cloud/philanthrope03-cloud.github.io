from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import AuditLog
from accounts.utils import role_required
from appointments.forms import ScheduleAppointmentForm
from appointments.models import Appointment, Message
from patients.models import Patient, PatientRecord


def _audit_sensitive_access(request, patient, granted: bool, reason: str) -> None:
    actor = request.user if request.user.is_authenticated else None
    viewer_role = getattr(getattr(request.user, "profile", None), "role", "")
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    ip_address = forwarded_for.split(",")[0].strip() if forwarded_for else (request.META.get("REMOTE_ADDR") or "")
    user_agent = (request.META.get("HTTP_USER_AGENT") or "")[:255]

    try:
        AuditLog.objects.create(
            actor=actor,
            action="READ",
            method=(request.method or "GET")[:8],
            path=(request.path or "")[:255],
            status_code=200,
            ip_address=ip_address or None,
            user_agent=user_agent,
            object_type="patient_sensitive_record",
            object_id=str(patient.pk),
            details={
                "patient_id": patient.pk,
                "patient_name": f"{patient.first_name} {patient.last_name}".strip(),
                "viewer_role": viewer_role,
                "access_granted": granted,
                "reason": reason,
            },
        )
    except Exception:
        return


@login_required
@role_required(["DOCTOR"])
def doctor_dashboard(request):
    doctor = getattr(request.user, "doctor_profile", None)
    if doctor is None:
        messages.warning(request, "Votre profil medecin n'est pas encore lie a ce compte.")
        return render(
            request,
            "doctors/doctor_dashboard.html",
            {
                "doctor": None,
                "appointments": [],
                "patients": [],
                "pending_count": 0,
                "message_threads": [],
                "unread_count": 0,
            },
        )

    appointments = Appointment.objects.filter(doctor=doctor).order_by("appointment_date")
    patient_ids = appointments.values_list("patient_id", flat=True).distinct()
    patients = Patient.objects.filter(id__in=patient_ids)
    pending_count = appointments.filter(status="PENDING").count()
    message_threads = Message.objects.filter(parent__isnull=True).filter(
        Q(recipient=request.user) | Q(sender=request.user)
    )[:5]
    unread_count = Message.objects.filter(recipient=request.user, read=False).count()

    return render(
        request,
        "doctors/doctor_dashboard.html",
        {
            "doctor": doctor,
            "appointments": appointments,
            "patients": patients,
            "pending_count": pending_count,
            "message_threads": message_threads,
            "unread_count": unread_count,
        },
    )


@login_required
@role_required(["DOCTOR", "ADMIN"])
def patient_record_detail(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    record = getattr(patient, "record", None)
    viewer_doctor = getattr(request.user, "doctor_profile", None)
    viewer_role = getattr(getattr(request.user, "profile", None), "role", "")
    is_admin_viewer = viewer_role == "ADMIN"
    can_view_sensitive = bool(
        record
        and (
            is_admin_viewer
            or (
                viewer_doctor
                and patient.treating_doctor_id == viewer_doctor.id
                and record.share_sensitive_with_treating_doctor
            )
        )
    )
    can_schedule_appointment = viewer_doctor is not None
    sensitive_access_reason = "no_record"
    if record:
        if is_admin_viewer:
            sensitive_access_reason = "admin_access"
        elif viewer_doctor and patient.treating_doctor_id != viewer_doctor.id:
            sensitive_access_reason = "not_treating_doctor"
        elif viewer_doctor and not record.share_sensitive_with_treating_doctor:
            sensitive_access_reason = "patient_sharing_disabled"
        elif viewer_doctor and patient.treating_doctor_id == viewer_doctor.id:
            sensitive_access_reason = "treating_doctor_access"
        else:
            sensitive_access_reason = "profile_not_linked"

    if request.method == "POST":
        form = ScheduleAppointmentForm(request.POST)
        if form.is_valid():
            if viewer_doctor is None:
                messages.error(request, "Impossible de programmer ce rendez-vous sans profil medecin lie.")
                return redirect("doctors:patient_record", pk=patient.pk)

            appointment_date = form.cleaned_data["appointment_date"]
            duration_minutes = form.cleaned_data["duration_minutes"]
            end_at = appointment_date + timedelta(minutes=duration_minutes)

            overlaps = Appointment.objects.filter(
                doctor=viewer_doctor,
                status__in=["PENDING", "CONFIRMED"],
                appointment_date__lt=end_at,
                appointment_date__gte=appointment_date - timedelta(hours=4),
            )
            for existing in overlaps:
                existing_end = existing.appointment_date + timedelta(minutes=existing.duration_minutes)
                if existing.appointment_date < end_at and existing_end > appointment_date:
                    messages.error(request, "Ce creneau est deja occupe pour ce medecin.")
                    return redirect("doctors:patient_record", pk=patient.pk)

            appt = Appointment.objects.create(
                patient=patient,
                doctor=viewer_doctor,
                appointment_date=appointment_date,
                duration_minutes=duration_minutes,
                reason=form.cleaned_data["reason"],
                status="CONFIRMED",
            )
            messages.success(request, "Rendez-vous programme et confirme.")
            if patient.email:
                send_mail(
                    "Rendez-vous confirme",
                    f"Votre rendez-vous est programme le {appt.appointment_date:%d/%m/%Y %H:%M}.",
                    getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@localhost"),
                    [patient.email],
                )
            return redirect("doctors:doctor_dashboard")
    else:
        form = ScheduleAppointmentForm()

    if request.method in {"GET", "HEAD"} and record:
        _audit_sensitive_access(
            request=request,
            patient=patient,
            granted=can_view_sensitive,
            reason=sensitive_access_reason,
        )

    return render(
        request,
        "doctors/patient_record.html",
        {
            "patient": patient,
            "record": record,
            "form": form,
            "can_view_sensitive": can_view_sensitive,
            "viewer_doctor": viewer_doctor,
            "is_admin_viewer": is_admin_viewer,
            "can_schedule_appointment": can_schedule_appointment,
        },
    )


@login_required
@role_required(["DOCTOR", "ADMIN"])
def mark_patient_urgent(request, pk):
    if request.method != "POST":
        messages.error(request, "Action invalide.")
        return redirect("doctors:patient_record", pk=pk)

    patient = get_object_or_404(Patient, pk=pk)
    record, _ = PatientRecord.objects.get_or_create(patient=patient)
    record.urgent = True
    record.save(update_fields=["urgent", "updated_at"])
    messages.success(request, "Le dossier patient a ete marque comme urgent.")
    return redirect("doctors:patient_record", pk=patient.pk)
