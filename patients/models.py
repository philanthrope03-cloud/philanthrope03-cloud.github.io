from datetime import date

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models


class Patient(models.Model):
    GENDER_CHOICES = [
        ("M", "Masculin"),
        ("F", "Feminin"),
    ]

    BLOOD_TYPE_CHOICES = [
        ("", "Inconnu"),
        ("A+", "A+"),
        ("A-", "A-"),
        ("B+", "B+"),
        ("B-", "B-"),
        ("AB+", "AB+"),
        ("AB-", "AB-"),
        ("O+", "O+"),
        ("O-", "O-"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="patient_profile",
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField()
    national_id = models.CharField(max_length=32, blank=True, null=True, unique=True)
    blood_type = models.CharField(max_length=3, choices=BLOOD_TYPE_CHOICES, blank=True, default="")
    emergency_contact_name = models.CharField(max_length=120, blank=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True)
    insurance_provider = models.CharField(max_length=120, blank=True)
    insurance_number = models.CharField(max_length=80, blank=True)
    consent_to_share_data = models.BooleanField(default=False)
    treating_doctor = models.ForeignKey(
        "doctors.Doctor",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_patients",
    )
    activation_token = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["last_name", "first_name"]),
            models.Index(fields=["date_of_birth"]),
        ]

    def clean(self):
        if self.date_of_birth and self.date_of_birth > date.today():
            raise ValidationError({"date_of_birth": "La date de naissance ne peut pas etre dans le futur."})

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class PatientRecord(models.Model):
    """Medical information provided by the patient visible to doctor/admin."""

    patient = models.OneToOneField(Patient, on_delete=models.CASCADE, related_name="record")
    medical_history = models.TextField(blank=True)
    current_state = models.TextField(blank=True)
    medications = models.TextField(blank=True)
    allergies = models.TextField(blank=True)
    sensitive_medical_history = models.TextField(blank=True)
    sensitive_current_treatment = models.TextField(blank=True)
    sensitive_notes = models.TextField(blank=True)
    share_sensitive_with_treating_doctor = models.BooleanField(default=False)
    urgent = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Record({self.patient})"
