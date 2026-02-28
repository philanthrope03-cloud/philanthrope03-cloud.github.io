from django.contrib import admin

from .models import AuditLog, PasswordToken, Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role")
    list_filter = ("role",)
    search_fields = ("user__username", "user__email")


@admin.register(PasswordToken)
class PasswordTokenAdmin(admin.ModelAdmin):
    list_display = ("user", "created_at")
    search_fields = ("user__username", "user__email", "token")
    readonly_fields = ("token", "created_at")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "method", "path", "status_code")
    list_filter = ("action", "method", "status_code", "created_at")
    search_fields = ("path", "actor__username", "actor__email", "object_type", "object_id")
    readonly_fields = (
        "actor",
        "action",
        "method",
        "path",
        "status_code",
        "ip_address",
        "user_agent",
        "object_type",
        "object_id",
        "details",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
