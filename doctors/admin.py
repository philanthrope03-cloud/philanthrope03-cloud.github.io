from django.contrib import admin
from .models import Doctor


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'speciality', 'email', 'phone', 'available')
    list_filter = ('speciality', 'available')
    search_fields = ('first_name', 'last_name', 'email')
    raw_id_fields = ('user',)
