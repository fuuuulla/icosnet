from django.shortcuts import redirect
from django.urls import reverse


class ChangementMotDePasseObligatoire:
    """Tant que l'utilisateur n'a pas changé son mot de passe temporaire,
    toutes les pages le renvoient vers la page de changement."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if user.is_authenticated and getattr(user, "doit_changer_mot_de_passe", False):
            autorisees = (
                reverse("accounts:password_change"),
                reverse("accounts:logout"),
            )
            if request.path not in autorisees and not request.path.startswith(
                ("/static/", "/media/", "/admin/")
            ):
                return redirect("accounts:password_change")
        return self.get_response(request)