from django.urls import path

from . import views

app_name = "patients"

urlpatterns = [
    path("", views.patient_list, name="patient_list"),
    path("create/", views.patient_create, name="patient_create"),
    path("<int:pk>/", views.patient_detail, name="patient_detail"),
    path("my/", views.patient_dashboard, name="patient_dashboard"),
    path("medical-info/", views.edit_medical_info, name="patient_medical_info"),
    path("setup-password/", views.setup_password_start, name="setup_password_start"),
    path("activate/<str:token>/", views.set_password, name="set_password"),
]
