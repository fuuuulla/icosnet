from urllib.parse import urlencode

from django.contrib import messages
from django.db import IntegrityError
from django.db.models import Count, Prefetch, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from accounts.models import Utilisateur
from accounts.services import RegleMetierError
from core.decorators import role_requis

from . import services
from .forms import SessionForm
from .models import DemandeStage, ProjetStage, SessionStage, Voeu

RH = Utilisateur.Role.RH_ADMIN

ONGLETS_DEMANDES = {
    DemandeStage.Statut.EN_ATTENTE_EXAMEN: "À examiner",
    DemandeStage.Statut.ACCEPTEE: "Acceptées",
    DemandeStage.Statut.REFUSEE: "Refusées",
    DemandeStage.Statut.ANNULEE: "Annulées",
}


# ---------- Sessions ----------

@role_requis(RH)
def sessions_liste(request):
    sessions = SessionStage.objects.annotate(
        nb_projets=Count("projets", distinct=True),
        nb_demandes=Count("demandes", distinct=True),
        nb_a_examiner=Count(
            "demandes", distinct=True,
            filter=Q(demandes__statut=DemandeStage.Statut.EN_ATTENTE_EXAMEN),
        ),
    )
    return render(request, "rh/sessions_liste.html", {"sessions": sessions})


@role_requis(RH)
def session_form(request, pk=None):
    session = get_object_or_404(SessionStage, pk=pk) if pk else None
    form = SessionForm(request.POST or None, instance=session)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "La session a été enregistrée.")
        return redirect("recrutement:rh_sessions")
    return render(request, "rh/session_form.html", {"form": form, "session": session})


@role_requis(RH)
@require_POST
def session_action(request, pk, action):
    session = get_object_or_404(SessionStage, pk=pk)
    nom = session.nom_session
    try:
        if action == "ouvrir":
            services.ouvrir_session(session)
            messages.success(request, f"« {nom} » est ouverte aux candidatures.")
        elif action == "cloturer":
            services.cloturer_session(session)
            messages.success(request, f"« {nom} » est clôturée.")
        elif action == "supprimer":
            services.supprimer_session(session)
            messages.success(request, f"« {nom} » a été supprimée.")
        else:
            messages.error(request, "Action inconnue.")
    except RegleMetierError as erreur:
        messages.error(request, str(erreur))
    return redirect("recrutement:rh_sessions")


# ---------- Demandes ----------

@role_requis(RH)
def demandes_liste(request):
    sessions = list(SessionStage.objects.all())

    param = request.GET.get("session")
    if param is None:  # par défaut : la session ouverte, sinon la plus récente
        courante = next((s for s in sessions if s.statut == SessionStage.Statut.OUVERTE), None) \
            or (sessions[0] if sessions else None)
        session_choisie = courante.pk if courante else None
    elif param.isdigit() and any(s.pk == int(param) for s in sessions):
        session_choisie = int(param)
    else:
        session_choisie = None  # toutes les sessions

    q = request.GET.get("q", "").strip()
    statut = request.GET.get("statut", "")
    if statut not in DemandeStage.Statut.values:
        statut = ""

    base = DemandeStage.objects.select_related("session")
    if session_choisie:
        base = base.filter(session_id=session_choisie)
    if q:
        base = base.filter(Q(nom__icontains=q) | Q(prenom__icontains=q) | Q(email__icontains=q))

    comptes = dict(base.order_by().values_list("statut").annotate(n=Count("pk")))
    demandes = base.filter(statut=statut) if statut else base
    demandes = demandes.prefetch_related(
        Prefetch("voeux", queryset=Voeu.objects.select_related("projet").order_by("ordre_preference"))
    )

    cle_session = session_choisie or "tous"

    def url(code):
        params = {"session": cle_session, "q": q, "statut": code}
        return "?" + urlencode({k: v for k, v in params.items() if v})

    onglets = [{"libelle": "Toutes", "nombre": sum(comptes.values()), "url": url(""), "actif": statut == ""}]
    for code, libelle in ONGLETS_DEMANDES.items():
        onglets.append({"libelle": libelle, "nombre": comptes.get(code, 0),
                        "url": url(code), "actif": statut == code})

    return render(request, "rh/demandes_liste.html", {
        "demandes": demandes, "sessions": sessions, "session_choisie": session_choisie,
        "q": q, "statut": statut, "onglets": onglets,
    })


@role_requis(RH)
def demande_detail(request, pk):
    demande = get_object_or_404(
        DemandeStage.objects.select_related("session", "stagiaire__utilisateur"), pk=pk
    )
    voeux = demande.voeux.select_related("projet__encadrant__utilisateur").order_by("ordre_preference")
    return render(request, "rh/demande_detail.html", {"demande": demande, "voeux": voeux})


@role_requis(RH)
def demande_cv(request, pk):
    """Le CV n'est accessible qu'au RH connecté."""
    demande = get_object_or_404(DemandeStage, pk=pk)
    try:
        fichier = demande.cv.open("rb")
    except FileNotFoundError:
        raise Http404("CV introuvable")
    nom = f"CV-{slugify(demande.nom)}-{slugify(demande.prenom)}.pdf"
    return FileResponse(fichier, content_type="application/pdf", filename=nom)


@role_requis(RH)
@require_POST
def demande_action(request, pk, action):
    demande = get_object_or_404(DemandeStage, pk=pk)
    try:
        if action == "accepter":
            resultat = services.accepter_demande(demande)
            if resultat == "cree":
                messages.success(
                    request,
                    f"Demande acceptée. Le compte de {demande.nom_complet} a été créé et ses "
                    f"identifiants ont été envoyés à {demande.email}.",
                )
            else:
                messages.success(
                    request,
                    f"Demande acceptée. Le compte existant de {demande.nom_complet} "
                    "a été rattaché à cette demande.",
                )
        elif action == "refuser":
            services.refuser_demande(demande)
            messages.success(request, f"La demande de {demande.nom_complet} a été refusée.")
        else:
            messages.error(request, "Action inconnue.")
    except RegleMetierError as erreur:
        messages.error(request, str(erreur))
    except IntegrityError:
        messages.error(request, "Ce stagiaire a déjà une demande acceptée pour cette session.")
    return redirect("recrutement:rh_demande", pk=pk)

@role_requis(RH)
def projets_liste(request):
    sessions = list(SessionStage.objects.all())

    param = request.GET.get("session", "tous")

    if param.isdigit() and any(s.pk == int(param) for s in sessions):
        session_choisie = int(param)
    else:
        session_choisie = None

    projets = (
        ProjetStage.objects.all()
        .select_related("session", "encadrant__utilisateur")
        .annotate(nb_voeux=Count("voeux", distinct=True))
        .order_by("-pk")
    )

    if session_choisie:
        projets = projets.filter(session_id=session_choisie)

    return render(request, "rh/projets_liste.html", {
        "projets": projets,
        "sessions": sessions,
        "session_choisie": session_choisie,
    })