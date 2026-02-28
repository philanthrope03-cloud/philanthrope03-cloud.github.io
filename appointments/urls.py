from django.urls import path

from . import views

app_name = "appointments"

urlpatterns = [
    path("book/", views.book_appointment, name="book_appointment"),
    path("<int:pk>/cancel/", views.cancel_appointment, name="cancel_appointment"),
    path("doctor/", views.doctor_dashboard, name="doctor_dashboard"),
    path("messages/", views.inbox, name="appointments_inbox"),
    path("<int:pk>/confirm/", views.confirm_appointment, name="confirm_appointment"),
    path("<int:pk>/decline/", views.decline_appointment, name="decline_appointment"),
    path("messages/<int:pk>/reply/", views.reply_message, name="reply_message"),
]
