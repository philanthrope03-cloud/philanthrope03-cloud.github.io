from django.contrib import admin

from .models import Appointment, Message


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("patient", "doctor", "appointment_date", "duration_minutes", "status", "created_at")
    list_filter = ("status", "doctor")
    search_fields = (
        "patient__first_name",
        "patient__last_name",
        "doctor__first_name",
        "doctor__last_name",
    )


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("subject", "sender", "recipient", "patient", "created_at", "read")
    list_filter = ("read",)
    search_fields = ("subject", "body", "sender__username", "recipient__username")
