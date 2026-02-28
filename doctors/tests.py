from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from accounts.models import AuditLog, Profile
from doctors.models import Doctor
from patients.models import Patient, PatientRecord


class DoctorsFlowTests(TestCase):
    def setUp(self):
        self.doctor_user = User.objects.create_user(username="doc", password="pass12345")
        Profile.objects.create(user=self.doctor_user, role="DOCTOR")
        self.doctor_profile = Doctor.objects.create(
            user=self.doctor_user,
            first_name="Alice",
            last_name="Martin",
            speciality="GEN",
            phone="0100000000",
            email="alice@example.com",
        )

        self.other_doctor_user = User.objects.create_user(username="doc2", password="pass12345")
        Profile.objects.create(user=self.other_doctor_user, role="DOCTOR")
        self.other_doctor_profile = Doctor.objects.create(
            user=self.other_doctor_user,
            first_name="Bruno",
            last_name="Diallo",
            speciality="CARDIO",
            phone="0200000000",
            email="bruno@example.com",
        )
        self.admin_user = User.objects.create_user(username="admin", password="pass12345")
        Profile.objects.create(user=self.admin_user, role="ADMIN")

        self.patient = Patient.objects.create(
            first_name="Paul",
            last_name="Durand",
            date_of_birth="1985-05-05",
            gender="M",
            phone="0101010101",
            address="Adresse",
        )

    def test_mark_patient_urgent_requires_post(self):
        self.client.login(username="doc", password="pass12345")

        response = self.client.get(reverse("doctors:patient_mark_urgent", args=[self.patient.pk]))

        self.assertEqual(response.status_code, 302)
        self.assertFalse(PatientRecord.objects.filter(patient=self.patient, urgent=True).exists())

    def test_sensitive_data_hidden_for_non_treating_doctor(self):
        self.patient.treating_doctor = self.other_doctor_profile
        self.patient.save(update_fields=["treating_doctor"])
        PatientRecord.objects.create(
            patient=self.patient,
            sensitive_medical_history="VIH - confidentiel",
            share_sensitive_with_treating_doctor=True,
        )

        self.client.login(username="doc", password="pass12345")
        response = self.client.get(reverse("doctors:patient_record", args=[self.patient.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Acces refuse")
        self.assertNotContains(response, "VIH - confidentiel")
        log = AuditLog.objects.filter(
            object_type="patient_sensitive_record",
            object_id=str(self.patient.pk),
            actor=self.doctor_user,
        ).first()
        self.assertIsNotNone(log)
        self.assertFalse(bool((log.details or {}).get("access_granted")))

    def test_sensitive_data_visible_for_treating_doctor(self):
        self.patient.treating_doctor = self.doctor_profile
        self.patient.save(update_fields=["treating_doctor"])
        PatientRecord.objects.create(
            patient=self.patient,
            sensitive_medical_history="Suivi psychologique prive",
            share_sensitive_with_treating_doctor=True,
        )

        self.client.login(username="doc", password="pass12345")
        response = self.client.get(reverse("doctors:patient_record", args=[self.patient.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Suivi psychologique prive")
        log = AuditLog.objects.filter(
            object_type="patient_sensitive_record",
            object_id=str(self.patient.pk),
            actor=self.doctor_user,
        ).first()
        self.assertIsNotNone(log)
        self.assertTrue(bool((log.details or {}).get("access_granted")))

    def test_sensitive_data_visible_for_admin(self):
        self.patient.treating_doctor = self.other_doctor_profile
        self.patient.save(update_fields=["treating_doctor"])
        PatientRecord.objects.create(
            patient=self.patient,
            sensitive_medical_history="Donnee admin",
            share_sensitive_with_treating_doctor=False,
        )

        self.client.login(username="admin", password="pass12345")
        response = self.client.get(reverse("doctors:patient_record", args=[self.patient.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Donnee admin")
        self.assertContains(response, "Acces administrateur")
        log = AuditLog.objects.filter(
            object_type="patient_sensitive_record",
            object_id=str(self.patient.pk),
            actor=self.admin_user,
        ).first()
        self.assertIsNotNone(log)
        self.assertTrue(bool((log.details or {}).get("access_granted")))
