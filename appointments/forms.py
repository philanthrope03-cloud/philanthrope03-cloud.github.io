from datetime import timedelta

from django import forms
from django.contrib.auth.models import User
from django.utils import timezone

from doctors.models import Doctor
from patients.models import Patient

from .models import Appointment, Message


class AppointmentCreateForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ["doctor", "appointment_date", "duration_minutes", "reason"]
        widgets = {
            "appointment_date": forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}),
            "duration_minutes": forms.NumberInput(attrs={"class": "form-control", "min": "10", "max": "240"}),
            "reason": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        self.patient = kwargs.pop("patient", None)
        super().__init__(*args, **kwargs)
        self.fields["doctor"].queryset = Doctor.objects.filter(available=True)
        self.fields["duration_minutes"].initial = 30

    def clean_appointment_date(self):
        appointment_date = self.cleaned_data["appointment_date"]
        if timezone.is_naive(appointment_date):
            appointment_date = timezone.make_aware(appointment_date, timezone.get_current_timezone())
        if appointment_date <= timezone.now():
            raise forms.ValidationError("La date du rendez-vous doit etre dans le futur.")
        return appointment_date

    def clean(self):
        cleaned_data = super().clean()
        doctor = cleaned_data.get("doctor")
        appointment_date = cleaned_data.get("appointment_date")
        duration = cleaned_data.get("duration_minutes") or 30
        if doctor and appointment_date:
            end_at = appointment_date + timedelta(minutes=duration)
            conflicts = Appointment.objects.filter(
                doctor=doctor,
                status__in=["PENDING", "CONFIRMED"],
                appointment_date__lt=end_at,
                appointment_date__gte=appointment_date - timedelta(hours=4),
            ).exclude(pk=self.instance.pk)
            for appt in conflicts:
                appt_end = appt.appointment_date + timedelta(minutes=appt.duration_minutes)
                if appt.appointment_date < end_at and appt_end > appointment_date:
                    raise forms.ValidationError("Ce medecin a deja un rendez-vous sur ce creneau.")
        return cleaned_data


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ["recipient", "subject", "body"]
        widgets = {
            "subject": forms.TextInput(attrs={"class": "form-control"}),
            "body": forms.Textarea(attrs={"rows": 4, "class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        self.parent = kwargs.pop("parent", None)
        super().__init__(*args, **kwargs)

        if self.user is not None:
            if hasattr(self.user, "patient_profile"):
                doctor_user_ids = Doctor.objects.filter(available=True, user__isnull=False).values_list("user", flat=True)
                self.fields["recipient"].queryset = User.objects.filter(pk__in=doctor_user_ids)
            elif hasattr(self.user, "doctor_profile"):
                patient_user_ids = Patient.objects.filter(user__isnull=False).values_list("user", flat=True)
                self.fields["recipient"].queryset = User.objects.filter(pk__in=patient_user_ids)
            else:
                self.fields["recipient"].queryset = User.objects.none()

        if self.parent is not None and not self.initial.get("subject"):
            self.initial["subject"] = f"Re: {self.parent.subject or ''}".strip()

    def clean_recipient(self):
        recipient = self.cleaned_data["recipient"]
        if self.user and recipient == self.user:
            raise forms.ValidationError("Vous ne pouvez pas vous envoyer un message.")
        if recipient not in self.fields["recipient"].queryset:
            raise forms.ValidationError("Destinataire non autorise.")
        return recipient


class CancelForm(forms.Form):
    confirm = forms.BooleanField(required=True, label="Confirmer l'annulation")


class ScheduleAppointmentForm(forms.Form):
    appointment_date = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}),
        label="Date et heure",
    )
    duration_minutes = forms.IntegerField(
        min_value=10,
        max_value=240,
        initial=30,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
        label="Duree (minutes)",
    )
    reason = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
        label="Motif",
    )

    def clean_appointment_date(self):
        appointment_date = self.cleaned_data["appointment_date"]
        if timezone.is_naive(appointment_date):
            appointment_date = timezone.make_aware(appointment_date, timezone.get_current_timezone())
        if appointment_date <= timezone.now():
            raise forms.ValidationError("La date du rendez-vous doit etre dans le futur.")
        return appointment_date
