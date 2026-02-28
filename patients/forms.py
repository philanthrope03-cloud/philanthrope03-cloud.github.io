from datetime import date

from django import forms

from doctors.models import Doctor

from .models import Patient, PatientRecord


class PatientCreateForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = [
            "first_name",
            "last_name",
            "date_of_birth",
            "gender",
            "phone",
            "email",
            "address",
            "blood_type",
            "national_id",
            "emergency_contact_name",
            "emergency_contact_phone",
            "insurance_provider",
            "insurance_number",
            "consent_to_share_data",
        ]
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "address": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "gender": forms.Select(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "blood_type": forms.Select(attrs={"class": "form-control"}),
            "national_id": forms.TextInput(attrs={"class": "form-control"}),
            "emergency_contact_name": forms.TextInput(attrs={"class": "form-control"}),
            "emergency_contact_phone": forms.TextInput(attrs={"class": "form-control"}),
            "insurance_provider": forms.TextInput(attrs={"class": "form-control"}),
            "insurance_number": forms.TextInput(attrs={"class": "form-control"}),
        }
        labels = {
            "first_name": "Prenom",
            "last_name": "Nom de famille",
            "date_of_birth": "Date de naissance",
            "gender": "Genre",
            "phone": "Telephone",
            "email": "Email",
            "address": "Adresse",
            "blood_type": "Groupe sanguin",
            "national_id": "Identifiant national",
            "emergency_contact_name": "Contact d'urgence (nom)",
            "emergency_contact_phone": "Contact d'urgence (telephone)",
            "insurance_provider": "Assureur",
            "insurance_number": "Numero d'assurance",
            "consent_to_share_data": "Consentement au partage des donnees de sante",
        }

    def clean_date_of_birth(self):
        value = self.cleaned_data["date_of_birth"]
        if value > date.today():
            raise forms.ValidationError("La date de naissance ne peut pas etre dans le futur.")
        return value


class SetupPasswordEmailForm(forms.Form):
    email = forms.EmailField(
        label="Votre adresse email enregistree",
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "exemple@email.com"}),
    )


class SetPasswordForm(forms.Form):
    password1 = forms.CharField(
        label="Nouveau mot de passe",
        min_length=8,
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Minimum 8 caracteres"}),
    )
    password2 = forms.CharField(
        label="Confirmer le mot de passe",
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Repeter le mot de passe"}),
    )

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get("password1")
        p2 = cleaned_data.get("password2")
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Les mots de passe ne correspondent pas.")
        return cleaned_data


class PatientRecordForm(forms.ModelForm):
    treating_doctor = forms.ModelChoiceField(
        queryset=Doctor.objects.all().order_by("last_name", "first_name"),
        required=False,
        label="Medecin traitant",
        widget=forms.Select(attrs={"class": "form-control"}),
        empty_label="Aucun medecin selectionne",
    )

    class Meta:
        model = PatientRecord
        fields = [
            "medical_history",
            "current_state",
            "medications",
            "allergies",
            "sensitive_medical_history",
            "sensitive_current_treatment",
            "sensitive_notes",
            "share_sensitive_with_treating_doctor",
        ]
        widgets = {
            "medical_history": forms.Textarea(attrs={"rows": 4, "class": "form-control"}),
            "current_state": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
            "medications": forms.Textarea(attrs={"rows": 2, "class": "form-control"}),
            "allergies": forms.Textarea(attrs={"rows": 2, "class": "form-control"}),
            "sensitive_medical_history": forms.Textarea(attrs={"rows": 4, "class": "form-control"}),
            "sensitive_current_treatment": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
            "sensitive_notes": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
        }
        labels = {
            "medical_history": "Antecedents / Historique medical",
            "current_state": "Etat actuel / Symptomes",
            "medications": "Medicaments actuellement pris",
            "allergies": "Allergies",
            "sensitive_medical_history": "Historique sensible (visible uniquement par le medecin traitant)",
            "sensitive_current_treatment": "Traitements sensibles en cours",
            "sensitive_notes": "Notes sensibles",
            "share_sensitive_with_treating_doctor": "Autoriser le partage des informations sensibles avec mon medecin traitant",
        }

    def __init__(self, *args, patient=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.patient = patient
        if patient is not None:
            self.fields["treating_doctor"].initial = patient.treating_doctor
            self.fields["treating_doctor"].queryset = Doctor.objects.order_by("last_name", "first_name")

    def clean(self):
        cleaned_data = super().clean()
        sharing_enabled = cleaned_data.get("share_sensitive_with_treating_doctor")
        treating_doctor = cleaned_data.get("treating_doctor")
        if sharing_enabled and not treating_doctor:
            self.add_error("treating_doctor", "Selectionnez un medecin traitant pour activer ce partage.")
        return cleaned_data

    def save(self, commit=True):
        record = super().save(commit=commit)
        if self.patient is not None:
            self.patient.treating_doctor = self.cleaned_data.get("treating_doctor")
            self.patient.save(update_fields=["treating_doctor"])
        return record
