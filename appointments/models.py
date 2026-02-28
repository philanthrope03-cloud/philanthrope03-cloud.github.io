from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from doctors.models import Doctor
from patients.models import Patient


class Appointment(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "En attente"),
        ("CONFIRMED", "Confirme"),
        ("CANCELLED", "Annule"),
        ("COMPLETED", "Termine"),
    ]

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE)
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE)
    appointment_date = models.DateTimeField()
    duration_minutes = models.PositiveSmallIntegerField(default=30)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["doctor", "appointment_date"]),
            models.Index(fields=["patient", "appointment_date"]),
            models.Index(fields=["status"]),
        ]

    def clean(self):
        if self.appointment_date and self.appointment_date < timezone.now():
            raise ValidationError({"appointment_date": "La date du rendez-vous ne peut pas etre dans le passe."})

    def __str__(self):
        return f"{self.patient} - {self.doctor} ({self.appointment_date})"


class Message(models.Model):
    """Simple messaging between a patient and a doctor."""

    sender = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="sent_messages")
    recipient = models.ForeignKey("auth.User", on_delete=models.CASCADE, related_name="received_messages")
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="messages")
    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="messages",
    )
    subject = models.CharField(max_length=200, blank=True)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="replies",
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "created_at"]),
            models.Index(fields=["sender", "created_at"]),
            models.Index(fields=["patient", "created_at"]),
        ]

    def __str__(self):
        return f"Message from {self.sender} to {self.recipient} ({self.created_at:%Y-%m-%d %H:%M})"
