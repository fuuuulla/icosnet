from django.urls import path

from . import views, views_rh

app_name = "recrutement"

urlpatterns = [
    # Public
    path("deposer/", views.deposer, name="deposer"),
    path("deposer/confirmation/", views.confirmation, name="confirmation"),

    # Espace RH : sessions
    path("espace-rh/sessions/", views_rh.sessions_liste, name="rh_sessions"),
    path("espace-rh/sessions/nouvelle/", views_rh.session_form, name="rh_session_creer"),
    path("espace-rh/sessions/<int:pk>/modifier/", views_rh.session_form, name="rh_session_modifier"),
    path("espace-rh/sessions/<int:pk>/<slug:action>/", views_rh.session_action, name="rh_session_action"),

    # Espace RH : demandes
    path("espace-rh/demandes/", views_rh.demandes_liste, name="rh_demandes"),
    path("espace-rh/demandes/<int:pk>/", views_rh.demande_detail, name="rh_demande"),
    path("espace-rh/demandes/<int:pk>/cv/", views_rh.demande_cv, name="rh_demande_cv"),
    path("espace-rh/demandes/<int:pk>/<slug:action>/", views_rh.demande_action, name="rh_demande_action"),
]