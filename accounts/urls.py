from django.urls import path
from django.views.generic import TemplateView

app_name = "accounts"

urlpatterns = [
    # Provisoire : sera remplacée par la vraie vue de connexion (étape 10)
    path("connexion/", TemplateView.as_view(template_name="accounts/login.html"), name="login"),
]