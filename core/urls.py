from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("tableau-de-bord/", views.aiguillage, name="aiguillage"),
    path("espace-rh/", views.dashboard_rh, name="dashboard_rh"),
    path("espace-encadrant/", views.dashboard_encadrant, name="dashboard_encadrant"),
    path("espace-stagiaire/", views.dashboard_stagiaire, name="dashboard_stagiaire"),
]