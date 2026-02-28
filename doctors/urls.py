from django.urls import path

from . import views

app_name = "doctors"

urlpatterns = [
    path("dashboard/", views.doctor_dashboard, name="doctor_dashboard"),
    path("patient/<int:pk>/record/", views.patient_record_detail, name="patient_record"),
    path("patient/<int:pk>/mark-urgent/", views.mark_patient_urgent, name="patient_mark_urgent"),
]
