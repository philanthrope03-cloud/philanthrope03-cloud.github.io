from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from accounts.utils import role_required
from patients.models import Patient

from .forms import AppointmentCreateForm, CancelForm, MessageForm
from .models import Appointment, Message


@login_required
@role_required(["PATIENT"])
def book_appointment(request):
    patient = get_object_or_404(Patient, user=request.user)
    if request.method == "POST":
        form = AppointmentCreateForm(request.POST, patient=patient)
        if form.is_valid():
            appt = form.save(commit=False)
            appt.patient = patient
            appt.save()
            messages.success(request, "Rendez-vous demande. Le medecin pourra le confirmer.")
            return redirect("patients:patient_dashboard")
    else:
        form = AppointmentCreateForm(patient=patient)
    return render(request, "appointments/book.html", {"form": form})


@login_required
@role_required(["PATIENT"])
def cancel_appointment(request, pk):
    appt = get_object_or_404(Appointment, pk=pk, patient__user=request.user)
    if request.method == "POST":
        form = CancelForm(request.POST)
        if form.is_valid():
            appt.status = "CANCELLED"
            appt.save(update_fields=["status"])
            messages.success(request, "Rendez-vous annule.")
            return redirect("patients:patient_dashboard")
    else:
        form = CancelForm()
    return render(request, "appointments/cancel.html", {"form": form, "appointment": appt})


@login_required
@role_required(["DOCTOR"])
def doctor_dashboard(request):
    doctor = request.user.doctor_profile
    appointments = Appointment.objects.filter(doctor=doctor).order_by("-appointment_date")
    return render(request, "appointments/doctor_dashboard.html", {"appointments": appointments})


@login_required
@role_required(["PATIENT", "DOCTOR"])
def inbox(request):
    threads = Message.objects.filter(parent__isnull=True).filter(
        Q(recipient=request.user) | Q(sender=request.user)
    )
    Message.objects.filter(recipient=request.user, read=False).update(read=True)

    if request.method == "POST":
        form = MessageForm(request.POST, user=request.user)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.sender = request.user

            if hasattr(request.user, "patient_profile"):
                msg.patient = request.user.patient_profile
            elif hasattr(msg.recipient, "patient_profile"):
                msg.patient = msg.recipient.patient_profile
            else:
                messages.error(request, "Message invalide: aucun patient rattache a la conversation.")
                return redirect("appointments:appointments_inbox")

            msg.save()

            if msg.recipient.email:
                link = settings.SITE_DOMAIN.rstrip("/") + reverse("appointments:appointments_inbox")
                subject = f"Nouveau message - {msg.sender.get_full_name() or msg.sender.username}"
                body = f"Vous avez recu un message.\n\n{msg.body}\n\nVoir: {link}"
                send_mail(
                    subject,
                    body,
                    getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@localhost"),
                    [msg.recipient.email],
                )

            messages.success(request, "Message envoye.")
            return redirect("appointments:appointments_inbox")
    else:
        initial = {}
        recipient_qs = MessageForm(user=request.user).fields["recipient"].queryset
        recipient_param = request.GET.get("recipient")
        if recipient_param and recipient_param.isdigit():
            recipient_id = int(recipient_param)
            if recipient_qs.filter(pk=recipient_id).exists():
                initial["recipient"] = recipient_id
        form = MessageForm(user=request.user, initial=initial)

    return render(request, "appointments/inbox.html", {"threads": threads, "form": form})


@login_required
@role_required(["PATIENT", "DOCTOR"])
def reply_message(request, pk):
    parent = get_object_or_404(Message, pk=pk)

    if request.user not in [parent.recipient, parent.sender]:
        messages.error(request, "Permission refusee.")
        return redirect("appointments:appointments_inbox")

    recipient = parent.sender if request.user == parent.recipient else parent.recipient

    if request.method == "POST":
        form = MessageForm(request.POST, user=request.user, parent=parent)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.sender = request.user
            msg.recipient = recipient
            msg.parent = parent
            msg.patient = parent.patient
            msg.save()

            if msg.recipient.email:
                send_mail(
                    f"Re: {parent.subject or '(sans objet)'}",
                    msg.body,
                    getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@localhost"),
                    [msg.recipient.email],
                )
            messages.success(request, "Reponse envoyee.")
            return redirect("appointments:appointments_inbox")
    else:
        form = MessageForm(user=request.user, parent=parent, initial={"recipient": recipient.pk})

    return render(request, "appointments/reply.html", {"form": form, "parent": parent})


@login_required
@role_required(["DOCTOR"])
def confirm_appointment(request, pk):
    appt = get_object_or_404(Appointment, pk=pk, doctor__user=request.user)
    if request.method != "POST":
        messages.error(request, "Action invalide.")
        return redirect("appointments:doctor_dashboard")

    appt.status = "CONFIRMED"
    appt.save(update_fields=["status"])
    messages.success(request, "Rendez-vous confirme.")
    return redirect("appointments:doctor_dashboard")


@login_required
@role_required(["DOCTOR"])
def decline_appointment(request, pk):
    appt = get_object_or_404(Appointment, pk=pk, doctor__user=request.user)
    if request.method != "POST":
        messages.error(request, "Action invalide.")
        return redirect("appointments:doctor_dashboard")

    appt.status = "CANCELLED"
    appt.save(update_fields=["status"])
    messages.success(request, "Rendez-vous refuse.")
    return redirect("appointments:doctor_dashboard")
