from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

admin.site.site_header = "Systeme Hospitalier"
admin.site.site_title = "Systeme Hospitalier"
admin.site.index_title = "Tableau de bord administrateur"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("accounts.urls")),
    path("patients/", include("patients.urls", namespace="patients")),
    path("appointments/", include("appointments.urls", namespace="appointments")),
    path("doctors/", include("doctors.urls", namespace="doctors")),
    path("", RedirectView.as_view(url="/accounts/login/", permanent=False)),
]
