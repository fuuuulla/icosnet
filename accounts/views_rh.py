from urllib.parse import urlencode

from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from core.decorators import role_requis

from . import services
from .forms import CreationRHForm
from .models import Utilisateur

RH = Utilisateur.Role.RH_ADMIN

ACTIONS = {
    "activer": (Utilisateur.Statut.ACTIF, "activé"),
    "suspendre": (Utilisateur.Statut.SUSPENDU, "suspendu"),
    "desactiver": (Utilisateur.Statut.DESACTIVE, "désactivé"),
}

LIBELLES_ONGLETS = {
    Utilisateur.Statut.ACTIF: "Actifs",
    Utilisateur.Statut.EN_ATTENTE: "En attente",
    Utilisateur.Statut.SUSPENDU: "Suspendus",
    Utilisateur.Statut.DESACTIVE: "Désactivés",
}


def _retour(request):
    """Revient à la page d'où part l'action (champ « next »), sinon à la liste."""
    suivant = request.POST.get("next", "")
    if suivant and url_has_allowed_host_and_scheme(suivant, allowed_hosts={request.get_host()}):
        return redirect(suivant)
    return redirect("accounts:rh_liste")


@role_requis(RH)
def liste(request):
    q = request.GET.get("q", "").strip()
    role = request.GET.get("role", "")
    statut = request.GET.get("statut", "")
    if role not in Utilisateur.Role.values:
        role = ""
    if statut not in Utilisateur.Statut.values:
        statut = ""

    comptes = dict(Utilisateur.objects.values_list("statut_compte").annotate(n=Count("pk")))

    utilisateurs = Utilisateur.objects.order_by("nom", "prenom")
    if q:
        utilisateurs = utilisateurs.filter(
            Q(nom__icontains=q) | Q(prenom__icontains=q) | Q(email__icontains=q)
        )
    if role:
        utilisateurs = utilisateurs.filter(role=role)
    if statut:
        utilisateurs = utilisateurs.filter(statut_compte=statut)

    def url(code):
        params = {"q": q, "role": role, "statut": code}
        return "?" + urlencode({k: v for k, v in params.items() if v})

    onglets = [{"libelle": "Tous", "nombre": sum(comptes.values()), "url": url(""), "actif": statut == ""}]
    for code, libelle in LIBELLES_ONGLETS.items():
        onglets.append({
            "libelle": libelle, "nombre": comptes.get(code, 0),
            "url": url(code), "actif": statut == code,
        })

    return render(request, "rh/utilisateurs_liste.html", {
        "utilisateurs": utilisateurs,
        "q": q, "role": role, "statut": statut,
        "roles": Utilisateur.Role.choices,
        "onglets": onglets,
        "total": sum(comptes.values()),
        "nb_actifs": comptes.get(Utilisateur.Statut.ACTIF, 0),
    })



@role_requis(RH)
def creer(request):
    form = CreationRHForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        try:
            utilisateur = services.creer_utilisateur(**form.cleaned_data)

        except services.RegleMetierError as erreur:
            messages.error(request, str(erreur))

        else:
            messages.success(
                request,
                f"Compte créé pour {utilisateur.nom_complet}. "
                "Ses identifiants lui ont été envoyés par e-mail.",
            )
            return redirect("accounts:rh_liste")

    return render(request, "rh/utilisateur_form.html", {"form": form})



@role_requis(RH)
@require_POST
def changer_statut(request, pk, action):
    if action not in ACTIONS:
        messages.error(request, "Action inconnue.")
        return _retour(request)
    cible = get_object_or_404(Utilisateur, pk=pk)
    statut, verbe = ACTIONS[action]
    try:
        services.changer_statut(request.user, cible, statut)
        messages.success(request, f"Le compte de {cible.nom_complet} a été {verbe}.")
    except services.RegleMetierError as erreur:
        messages.error(request, str(erreur))
    return _retour(request)


@role_requis(RH)
@require_POST
def supprimer(request, pk):
    cible = get_object_or_404(Utilisateur, pk=pk)
    nom = cible.nom_complet

    try:
        services.supprimer_utilisateur(request.user, cible)
        messages.success(request, f"Le compte de {nom} a été supprimé.")

    except services.RegleMetierError as erreur:
        messages.error(request, str(erreur))

    return _retour(request)
