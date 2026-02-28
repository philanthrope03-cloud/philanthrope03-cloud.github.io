from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from accounts.models import Profile
from doctors.models import Doctor
from patients.models import Patient


class PatientsFlowTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(username="reception", password="pass12345")
        Profile.objects.create(user=self.staff, role="RECEPTION")

    def test_patient_create_requires_role(self):
        response = self.client.get(reverse("patients:patient_create"))
        self.assertEqual(response.status_code, 302)

    def test_patient_create_with_email_creates_user_and_profile(self):
        self.client.login(username="reception", password="pass12345")

        response = self.client.post(
            reverse("patients:patient_create"),
            {
                "first_name": "Jean",
                "last_name": "Martin",
                "date_of_birth": "1990-01-01",
                "gender": "M",
                "phone": "0102030405",
                "email": "jean@example.com",
                "address": "12 rue test",
                "blood_type": "O+",
                "national_id": "ID123",
                "emergency_contact_name": "Marie Martin",
                "emergency_contact_phone": "0600000000",
                "insurance_provider": "CNAM",
                "insurance_number": "INS-001",
                "consent_to_share_data": "on",
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        patient = Patient.objects.get(email="jean@example.com")
        self.assertIsNotNone(patient.user)
        self.assertTrue(hasattr(patient.user, "profile"))
        self.assertEqual(patient.user.profile.role, "PATIENT")

    def test_patient_can_save_sensitive_info_and_choose_treating_doctor(self):
        patient_user = User.objects.create_user(username="pat", password="pass12345")
        Profile.objects.create(user=patient_user, role="PATIENT")
        patient = Patient.objects.create(
            user=patient_user,
            first_name="Jean",
            last_name="Martin",
            date_of_birth="1990-01-01",
            gender="M",
            phone="0102030405",
            email="jean@example.com",
            address="12 rue test",
        )
        doctor_user = User.objects.create_user(username="doc", password="pass12345")
        Profile.objects.create(user=doctor_user, role="DOCTOR")
        doctor = Doctor.objects.create(
            user=doctor_user,
            first_name="Alice",
            last_name="Martin",
            speciality="GEN",
            phone="0100000000",
            email="alice@example.com",
        )

        self.client.login(username="pat", password="pass12345")
        response = self.client.post(
            reverse("patients:patient_medical_info"),
            {
                "treating_doctor": doctor.pk,
                "medical_history": "Antecedents simples",
                "current_state": "Etat stable",
                "medications": "Paracetamol",
                "allergies": "Aucune",
                "sensitive_medical_history": "Donnee privee",
                "sensitive_current_treatment": "Traitement prive",
                "sensitive_notes": "Note privee",
                "share_sensitive_with_treating_doctor": "on",
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        patient.refresh_from_db()
        self.assertEqual(patient.treating_doctor, doctor)
        self.assertEqual(patient.record.sensitive_medical_history, "Donnee privee")
        self.assertTrue(patient.record.share_sensitive_with_treating_doctor)
