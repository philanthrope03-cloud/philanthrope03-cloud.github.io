from django.contrib.auth.models import User
from django.db import models


class Profile(models.Model):
    ROLE_CHOICES = [
        ("ADMIN", "Administrateur"),
        ("DOCTOR", "Medecin"),
        ("RECEPTION", "Receptionniste"),
        ("PATIENT", "Patient"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)

    def __str__(self):
        return f"{self.user.username} - {self.role}"


class PasswordToken(models.Model):
    """Token used to allow users created by admin to set/reset password."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="password_tokens")
    token = models.CharField(max_length=128, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"PasswordToken({self.user.username})"


class AuditLog(models.Model):
    """Minimal audit trail for sensitive operations on clinical data."""

    ACTION_CHOICES = [
        ("READ", "Lecture"),
        ("CREATE", "Creation"),
        ("UPDATE", "Mise a jour"),
        ("DELETE", "Suppression"),
        ("AUTH", "Authentification"),
    ]

    actor = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_logs")
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    method = models.CharField(max_length=8)
    path = models.CharField(max_length=255)
    status_code = models.PositiveSmallIntegerField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    object_type = models.CharField(max_length=100, blank=True)
    object_id = models.CharField(max_length=64, blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["created_at"]),
            models.Index(fields=["path"]),
            models.Index(fields=["actor", "created_at"]),
        ]

    def __str__(self):
        who = self.actor.username if self.actor else "anonymous"
        return f"[{self.created_at:%Y-%m-%d %H:%M}] {who} {self.method} {self.path}"
