from django.urls import path

from . import views

app_name = "recrutement"

urlpatterns = [
    path("deposer/", views.deposer, name="deposer"),
    path("deposer/confirmation/", views.confirmation, name="confirmation"),
]