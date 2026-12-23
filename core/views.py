from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from accounts.models import Utilisateur

from .decorators import role_requis

Role = Utilisateur.Role

CIBLES = {
    Role.RH_ADMIN: "core:dashboard_rh",
    Role.ENCADRANT: "core:dashboard_encadrant",
    Role.STAGIAIRE: "core:dashboard_stagiaire",
}


def home(request):
    return render(request, "core/home.html")


@login_required
def aiguillage(request):
    """Après la connexion : envoie chacun vers son espace selon son rôle."""
    return redirect(CIBLES[request.user.role])


@role_requis(Role.RH_ADMIN)
def dashboard_rh(request):
    return render(request, "core/dashboard.html", {"titre": "Espace RH / Admin"})


@role_requis(Role.ENCADRANT)
def dashboard_encadrant(request):
    return render(request, "core/dashboard.html", {"titre": "Espace encadrant"})


@role_requis(Role.STAGIAIRE)
def dashboard_stagiaire(request):
    return render(request, "core/dashboard.html", {"titre": "Espace stagiaire"})