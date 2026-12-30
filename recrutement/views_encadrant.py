from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import Encadrant, Utilisateur
from accounts.services import RegleMetierError
from core.decorators import role_requis

from . import services
from .forms import ProfilEncadrantForm, ProjetForm
from .models import ProjetStage, SessionStage


ENC = Utilisateur.Role.ENCADRANT


def _profil_encadrant(request):
    profil, _ = Encadrant.objects.get_or_create(
        utilisateur=request.user
    )
    return profil


# ---------- Profil Encadrant ----------


@role_requis(ENC)
def profil_encadrant(request):
    profil = _profil_encadrant(request)

    profil_renseigne = (
        bool(profil.experience.strip())
        and bool(profil.competences.strip())
        and profil.capacite_accueil > 0
    )

    mode_modification = (
        request.GET.get("modifier") == "1"
        or not profil_renseigne
    )

    form = ProfilEncadrantForm(
        request.POST or None,
        instance=profil
    )

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request,
            "Votre profil a été enregistré avec succès."
        )
        return redirect("recrutement:encadrant_profil")

    if request.method == "POST":
        mode_modification = True

    return render(
        request,
        "encadrant/profil.html",
        {
            "form": form,
            "profil": profil,
            "mode_modification": mode_modification,
        }
    )



# ---------- Liste des projets ----------

@role_requis(ENC)
def projets_liste(request):
    profil = _profil_encadrant(request)

    projets = (
        ProjetStage.objects
        .filter(encadrant=profil)
        .select_related("session")
        .annotate(nb_voeux=Count("voeux", distinct=True))
        .order_by("-id")
    )

    return render(
        request,
        "encadrant/projets_liste.html",
        {
            "profil": profil,
            "projets": projets,
        },
    )


# ---------- Détail d'un projet ----------

@role_requis(ENC)
def projet_detail(request, pk):
    profil = _profil_encadrant(request)

    projet = get_object_or_404(
        ProjetStage.objects
        .filter(encadrant=profil)
        .select_related("session")
        .annotate(nb_voeux=Count("voeux", distinct=True)),
        pk=pk,
    )

    return render(
        request,
        "encadrant/projet_detail.html",
        {"projet": projet},
    )


# ---------- Création / modification ----------

@role_requis(ENC)
def projet_form(request, pk=None):
    profil = _profil_encadrant(request)

    # Le profil doit être complété avant de proposer un projet.
    profil_complet = (
        bool(profil.experience.strip())
        and bool(profil.competences.strip())
        and profil.capacite_accueil > 0
    )

    if not profil_complet:
        messages.warning(
            request,
            "Veuillez compléter votre profil et votre capacité d'accueil "
            "avant de proposer un projet."
        )
        return redirect("recrutement:encadrant_profil")

    projet = None

    if pk is not None:
        projet = get_object_or_404(
            ProjetStage,
            pk=pk,
            encadrant=profil,
        )

        try:
            services.verifier_modifiable(projet)
        except RegleMetierError as erreur:
            messages.error(request, str(erreur))
            return redirect("recrutement:encadrant_projets")

        if projet.session.statut == SessionStage.Statut.CLOTUREE:
            messages.error(
                request,
                "Impossible de modifier un projet lié à une session clôturée."
            )
            return redirect("recrutement:encadrant_projets")

    form = ProjetForm(
        request.POST or None,
        instance=projet,
    )

    if request.method == "POST" and form.is_valid():
        try:
            projet_enregistre, renvoye = services.enregistrer_projet(
                form,
                profil,
            )

            if projet is None:
                messages.success(
                    request,
                    "Le projet a été créé avec succès et est désormais disponible aux candidatures."
                )
            else:
                messages.success(
                    request,
                    "Le projet a été modifié avec succès."
                )

            return redirect(
                "recrutement:encadrant_projet_detail",
                pk=projet_enregistre.pk,
            )

        except RegleMetierError as erreur:
            form.add_error(None, str(erreur))

    return render(
        request,
        "encadrant/projet_form.html",
        {
            "form": form,
            "projet": projet,
        },
    )


# ---------- Suppression ----------

@role_requis(ENC)
@require_POST
def projet_supprimer(request, pk):
    profil = _profil_encadrant(request)

    projet = get_object_or_404(
        ProjetStage,
        pk=pk,
        encadrant=profil,
    )

    try:
        titre = projet.titre
        services.supprimer_projet(projet)

        messages.success(
            request,
            f"Le projet « {titre} » a été supprimé."
        )

    except RegleMetierError as erreur:
        messages.error(request, str(erreur))

    return redirect("recrutement:encadrant_projets")
