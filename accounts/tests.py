from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import AuditLog, PasswordToken, Profile
from doctors.models import Doctor
from patients.models import Patient, PatientRecord


class AccountsFlowTests(TestCase):
    def test_dashboard_redirects_doctor_to_doctor_dashboard(self):
        user = User.objects.create_user(username="doc", password="pass12345")
        Profile.objects.create(user=user, role="DOCTOR")
        self.client.login(username="doc", password="pass12345")

        response = self.client.get(reverse("dashboard"))

        self.assertRedirects(response, reverse("doctors:doctor_dashboard"))

    def test_expired_password_token_redirects_to_setup(self):
        user = User.objects.create_user(username="alice", email="alice@example.com")
        token = PasswordToken.objects.create(user=user, token="expired-token")
        PasswordToken.objects.filter(pk=token.pk).update(
            created_at=timezone.now() - timedelta(hours=48)
        )

        response = self.client.get(reverse("accounts_set_password", args=["expired-token"]))

        self.assertRedirects(response, reverse("accounts_setup_password"))

    def test_admin_dashboard_shows_patient_personal_info(self):
        admin = User.objects.create_user(username="admin", password="pass12345")
        Profile.objects.create(user=admin, role="ADMIN")
        doc_user = User.objects.create_user(username="doc", password="pass12345")
        Profile.objects.create(user=doc_user, role="DOCTOR")
        doctor = Doctor.objects.create(
            user=doc_user,
            first_name="Alice",
            last_name="Martin",
            speciality="GEN",
            phone="0100000000",
            email="alice@example.com",
        )
        patient = Patient.objects.create(
            first_name="Paul",
            last_name="Durand",
            date_of_birth="1985-05-05",
            gender="M",
            phone="0101010101",
            email="paul@example.com",
            address="10 rue de Paris",
            national_id="NAT-001",
            blood_type="O+",
            emergency_contact_name="Marie",
            emergency_contact_phone="0600000000",
            insurance_provider="CNAM",
            insurance_number="INS-001",
            treating_doctor=doctor,
        )
        PatientRecord.objects.create(
            patient=patient,
            share_sensitive_with_treating_doctor=True,
        )

        self.client.login(username="admin", password="pass12345")
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Informations personnelles des patients")
        self.assertContains(response, "10 rue de Paris")
        self.assertContains(response, "NAT-001")
        self.assertContains(response, reverse("doctors:patient_record", args=[patient.pk]))

    def test_admin_dashboard_shows_sensitive_access_journal(self):
        admin = User.objects.create_user(username="admin", password="pass12345")
        Profile.objects.create(user=admin, role="ADMIN")
        patient = Patient.objects.create(
            first_name="Louise",
            last_name="Kone",
            date_of_birth="1992-06-10",
            gender="F",
            phone="0700000000",
            address="Abidjan",
        )
        AuditLog.objects.create(
            actor=admin,
            action="READ",
            method="GET",
            path=f"/doctors/patient/{patient.pk}/record/",
            status_code=200,
            object_type="patient_sensitive_record",
            object_id=str(patient.pk),
            details={
                "patient_id": patient.pk,
                "patient_name": f"{patient.first_name} {patient.last_name}",
                "viewer_role": "ADMIN",
                "access_granted": True,
                "reason": "admin_access",
            },
        )

        self.client.login(username="admin", password="pass12345")
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Journal des acces aux donnees sensibles")
        self.assertContains(response, "Louise Kone")
        self.assertContains(response, "Autorise")
