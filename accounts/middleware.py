from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.urls import reverse


class ChangementMotDePasseObligatoire:
    """1. RG2 : un compte qui n'est plus « Actif » est déconnecté immédiatement.
    2. Tant que le mot de passe temporaire n'est pas changé, tout renvoie vers
       la page de changement."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if user.is_authenticated:
            if user.statut_compte != "ACTIF":
                logout(request)
                messages.error(request, "Votre compte n'est plus actif. Contactez l'équipe RH.")
                return redirect("accounts:login")

            if user.doit_changer_mot_de_passe:
                autorisees = (
                    reverse("accounts:password_change"),
                    reverse("accounts:logout"),
                )
                if request.path not in autorisees and not request.path.startswith(
                    ("/static/", "/media/", "/admin/")
                ):
                    return redirect("accounts:password_change")
        return self.get_response(request)