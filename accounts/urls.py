from django.contrib.auth.views import (
    LogoutView,
    PasswordResetCompleteView,
    PasswordResetDoneView,
)
from django.urls import path

from . import views, views_rh

app_name = "accounts"

urlpatterns = [
    path("connexion/", views.ConnexionView.as_view(), name="login"),
    path("deconnexion/", LogoutView.as_view(), name="logout"),
    path("mot-de-passe/", views.ChangementMotDePasseView.as_view(), name="password_change"),

    # Mot de passe oublié
    path("mot-de-passe-oublie/", views.MotDePasseOublieView.as_view(), name="password_reset"),
    path("mot-de-passe-oublie/envoye/",
         PasswordResetDoneView.as_view(template_name="accounts/password_reset_done.html"),
         name="password_reset_done"),
    path("mot-de-passe-oublie/termine/",
         PasswordResetCompleteView.as_view(template_name="accounts/password_reset_complete.html"),
         name="password_reset_complete"),
    path("mot-de-passe-oublie/<uidb64>/<token>/",
         views.NouveauMotDePasseView.as_view(), name="password_reset_confirm"),

    # Espace RH : utilisateurs
    path("espace-rh/utilisateurs/", views_rh.liste, name="rh_liste"),
    path("espace-rh/utilisateurs/nouveau/", views_rh.creer, name="rh_creer"),
    path("espace-rh/utilisateurs/<int:pk>/statut/<slug:action>/", views_rh.changer_statut, name="rh_statut"),
    path("espace-rh/utilisateurs/<int:pk>/supprimer/", views_rh.supprimer, name="rh_supprimer"),
]