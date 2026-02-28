from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('redirect/', views.redirect_after_login, name='redirect_after_login'),
    path('setup-password/', views.setup_password_start, name='accounts_setup_password'),
    path('activate/<str:token>/', views.set_password, name='accounts_set_password'),
]
