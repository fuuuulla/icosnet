from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "accounts" # permet d'utiliser {% url 'accounts:login' %} dans les templates.

urlpatterns = [
    path("connexion/", views.ConnexionView.as_view(), name="login"),
    path("deconnexion/", LogoutView.as_view(), name="logout"),
    path("mot-de-passe/", views.ChangementMotDePasseView.as_view(), name="password_change"),
]