from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from appointments.models import Appointment
from doctors.models import Doctor
from patients.models import Patient


class AppointmentFlowTests(TestCase):
    def setUp(self):
        self.patient_user = User.objects.create_user(username="patient", password="pass12345")
        Profile.objects.create(user=self.patient_user, role="PATIENT")
        self.patient = Patient.objects.create(
            user=self.patient_user,
            first_name="Luc",
            last_name="Petit",
            date_of_birth="1992-02-02",
            gender="M",
            phone="0202020202",
            email="luc@example.com",
            address="Adresse",
        )

        self.doctor_user = User.objects.create_user(username="doctor", password="pass12345")
        Profile.objects.create(user=self.doctor_user, role="DOCTOR")
        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            first_name="Anne",
            last_name="Doc",
            speciality="GEN",
            phone="0303030303",
            email="anne.doc@example.com",
            available=True,
        )

    def test_book_appointment_rejects_past_date(self):
        self.client.login(username="patient", password="pass12345")
        past = (timezone.now() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")

        response = self.client.post(
            reverse("appointments:book_appointment"),
            {
                "doctor": self.doctor.pk,
                "appointment_date": past,
                "duration_minutes": 30,
                "reason": "Douleur",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Appointment.objects.count(), 0)

    def test_book_appointment_creates_pending_appointment(self):
        self.client.login(username="patient", password="pass12345")
        future = (timezone.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")

        response = self.client.post(
            reverse("appointments:book_appointment"),
            {
                "doctor": self.doctor.pk,
                "appointment_date": future,
                "duration_minutes": 30,
                "reason": "Controle",
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Appointment.objects.count(), 1)
        self.assertEqual(Appointment.objects.first().status, "PENDING")
