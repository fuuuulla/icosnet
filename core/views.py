from django.db.models import Count
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from recrutement.models import DemandeStage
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
    Statut = Utilisateur.Statut
    comptes = dict(Utilisateur.objects.values_list("statut_compte").annotate(n=Count("pk")))

    styles = [
        (Statut.ACTIF, "Actifs", "bg-emerald-600"),
        (Statut.EN_ATTENTE, "En attente", "bg-amber-400"),
        (Statut.SUSPENDU, "Suspendus", "bg-orange-600"),
        (Statut.DESACTIVE, "Désactivés", "bg-slate-400"),
    ]
    repartition = [
        {"libelle": libelle, "nombre": comptes.get(code, 0), "couleur": couleur}
        for code, libelle, couleur in styles
    ]

    en_attente = Utilisateur.objects.filter(statut_compte=Statut.EN_ATTENTE).order_by("-date_joined")
    return render(request, "rh/dashboard.html", {
    "total": sum(comptes.values()),
    "repartition": repartition,
    "en_attente": en_attente[:5],
    "en_attente_total": comptes.get(Statut.EN_ATTENTE, 0),
    "demandes_attente": DemandeStage.objects.filter(
        statut=DemandeStage.Statut.EN_ATTENTE_EXAMEN
    ).count(),
})


@role_requis(Role.ENCADRANT)
def dashboard_encadrant(request):
    return render(request, "core/dashboard.html", {"titre": "Espace encadrant"})


@role_requis(Role.STAGIAIRE)
def dashboard_stagiaire(request):
    return render(request, "core/dashboard.html", {"titre": "Espace stagiaire"})