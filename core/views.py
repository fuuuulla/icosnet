from django.db.models import Count
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse

from accounts.models import Encadrant, Utilisateur
from recrutement.models import DemandeStage, ProjetStage, SessionStage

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

    comptes = {
        ligne["statut_compte"]: ligne["nombre"]
        for ligne in Utilisateur.objects.values("statut_compte").annotate(
            nombre=Count("pk")
        )
    }

    total = sum(comptes.values())

    styles = [
        (Statut.ACTIF, "Actifs", "bg-emerald-600", "#059669"),
        (Statut.EN_ATTENTE, "En attente", "bg-amber-400", "#FBBF24"),
        (Statut.SUSPENDU, "Suspendus", "bg-orange-600", "#EA580C"),
        (Statut.DESACTIVE, "Désactivés", "bg-slate-400", "#94A3B8"),
    ]

    repartition = []
    offset = 0

    for code, libelle, classe, couleur in styles:
        nombre = comptes.get(code, 0)
        pourcentage = nombre * 100 / total if total else 0

        repartition.append({
            "libelle": libelle,
            "nombre": nombre,
            "classe": classe,
            "couleur": couleur,
            "pct": pourcentage,
            "offset": offset,
            "reste": 100 - pourcentage,
        })

        offset += pourcentage

    demandes_attente = DemandeStage.objects.filter(
        statut=DemandeStage.Statut.EN_ATTENTE_EXAMEN
    ).count()

    comptes_attente = comptes.get(Statut.EN_ATTENTE, 0)

    a_traiter = [
        {
            "libelle": "Demandes à examiner",
            "icone": "demandes",
            "nombre": demandes_attente,
            "url": reverse("recrutement:rh_demandes")
            + "?statut=EN_ATTENTE_EXAMEN",
        },
        {
            "libelle": "Comptes en attente",
            "icone": "users",
            "nombre": comptes_attente,
            "url": reverse("accounts:rh_liste") + "?statut=EN_ATTENTE",
        },
    ]

    return render(request, "rh/dashboard.html", {
        "total": total,
        "repartition": repartition,
        "a_traiter": a_traiter,
        "total_a_traiter": sum(
            element["nombre"] for element in a_traiter
        ),
        "en_attente": Utilisateur.objects.filter(
            statut_compte=Statut.EN_ATTENTE
        ).order_by("-date_joined")[:5],
        "en_attente_total": comptes_attente,
        "session_ouverte": SessionStage.objects.filter(
            statut=SessionStage.Statut.OUVERTE
        ).first(),
    })

@role_requis(Role.ENCADRANT)
def dashboard_encadrant(request):
    profil, _ = Encadrant.objects.get_or_create(
        utilisateur=request.user
    )

    projets = (
        ProjetStage.objects
        .filter(encadrant=profil)
        .select_related("session")
        .annotate(nb_voeux=Count("voeux", distinct=True))
        .order_by("-id")
    )

    statistiques = {
    "total": projets.count(),
}

    profil_complet = (
        bool(profil.experience.strip())
        and bool(profil.competences.strip())
        and profil.capacite_accueil > 0
    )

    return render(
        request,
        "encadrant/dashboard.html",
        {
            "profil": profil,
            "profil_complet": profil_complet,
            "statistiques": statistiques,
            "projets_recents": projets[:5],
        },
    )


@role_requis(Role.STAGIAIRE)
def dashboard_stagiaire(request):
    return render(request, "core/dashboard.html", {"titre": "Espace stagiaire"})