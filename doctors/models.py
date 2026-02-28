from django.db import models
from django.contrib.auth.models import User


class Doctor(models.Model):
    SPECIALITY_CHOICES = [
        ('CARDIO', 'Cardiologie'),
        ('DERMA', 'Dermatologie'),
        ('PED', 'Pédiatrie'),
        ('GEN', 'Médecine Générale'),
    ]

    user = models.OneToOneField(
        User, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='doctor_profile'
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    speciality = models.CharField(max_length=20, choices=SPECIALITY_CHOICES)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Dr. {self.first_name} {self.last_name} - {self.speciality}"
