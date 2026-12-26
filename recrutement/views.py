from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render

from . import services
from .forms import DemandeForm
from .models import DemandeStage, ProjetStage, SessionStage


def session_ouverte():
    """La campagne de candidature en cours (précondition de l'UC-03)."""
    return (
        SessionStage.objects.filter(statut=SessionStage.Statut.OUVERTE)
        .order_by("-date_debut").first()
    )


def deposer(request):
    campagne = session_ouverte()
    if campagne is None:
        return render(request, "recrutement/deposer.html", {"campagne": None})

    projets = ProjetStage.objects.filter(
        session=campagne, statut=ProjetStage.Statut.VALIDE
    ).order_by("titre")

    if request.method == "POST":
        form = DemandeForm(request.POST, request.FILES, session=campagne)
        if form.is_valid():
            try:
                demande = services.enregistrer_demande(form.cleaned_data, campagne)
            except IntegrityError:  # deux envois simultanés avec la même adresse
                form.add_error(None, "Une demande existe déjà avec cette adresse e-mail pour cette session.")
            else:
                request.session["derniere_demande"] = demande.pk
                return redirect("recrutement:confirmation")
    else:
        form = DemandeForm(session=campagne)

    return render(request, "recrutement/deposer.html", {
        "campagne": campagne, "projets": projets, "form": form,
    })


def confirmation(request):
    pk = request.session.get("derniere_demande")
    if not pk:
        return redirect("recrutement:deposer")
    demande = get_object_or_404(DemandeStage, pk=pk)
    return render(request, "recrutement/confirmation.html", {
        "demande": demande,
        "reference": f"DS-{demande.pk:05d}",
        "voeux": demande.voeux.select_related("projet"),
    })