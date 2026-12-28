from django.db import transaction
from django.db.models import ProtectedError

from accounts.models import Stagiaire, Utilisateur
from accounts.services import RegleMetierError, creer_utilisateur

from .models import DemandeStage, SessionStage, Voeu
from .models import ProjetStage  # à fusionner avec l'import existant de .models


@transaction.atomic
def enregistrer_demande(donnees, session):
    """UC-03 : enregistre la demande (statut « En attente d'examen ») et ses vœux classés."""
    demande = DemandeStage.objects.create(
        session=session,
        nom=donnees["nom"],
        prenom=donnees["prenom"],
        email=donnees["email"],
        informations_academiques=donnees["informations_academiques"],
        competences=donnees["competences"],
        cv=donnees["cv"],
    )
    for rang, cle in enumerate(("voeu1", "voeu2", "voeu3"), start=1):
        projet = donnees.get(cle)
        if projet:
            Voeu.objects.create(demande=demande, projet=projet, ordre_preference=rang)
    return demande


# ----- Sessions -----

def ouvrir_session(session):
    if session.statut == SessionStage.Statut.OUVERTE:
        raise RegleMetierError("Cette session est déjà ouverte.")

    if session.statut not in (
        SessionStage.Statut.EN_PREPARATION,
        SessionStage.Statut.CLOTUREE,
    ):
        raise RegleMetierError("Le statut de cette session ne permet pas son ouverture.")

    if SessionStage.objects.filter(
        statut=SessionStage.Statut.OUVERTE
    ).exclude(pk=session.pk).exists():
        raise RegleMetierError(
            "Une autre session est déjà ouverte aux candidatures : clôturez-la d'abord."
        )

    session.statut = SessionStage.Statut.OUVERTE
    session.save(update_fields=["statut"])


def cloturer_session(session):
    if session.statut != SessionStage.Statut.OUVERTE:
        raise RegleMetierError("Seule une session ouverte peut être clôturée.")
    session.statut = SessionStage.Statut.CLOTUREE
    session.save(update_fields=["statut"])


def supprimer_session(session):
    try:
        session.delete()
    except ProtectedError:
        raise RegleMetierError(
            "Cette session contient des projets ou des demandes : elle ne peut pas être "
            "supprimée. Clôturez-la plutôt."
        )


# ----- Traitement des demandes -----

@transaction.atomic
def accepter_demande(demande):
    """Crée le compte stagiaire, le profil et le lien, puis envoie les identifiants.
    Renvoie « cree » (nouveau compte) ou « existant » (compte rattaché)."""
    if demande.statut != DemandeStage.Statut.EN_ATTENTE_EXAMEN:
        raise RegleMetierError("Cette demande a déjà été traitée.")

    existant = Utilisateur.objects.filter(email__iexact=demande.email).first()

    if existant is None:
        # L'e-mail part dans creer_utilisateur : s'il échoue, tout est annulé
        utilisateur = creer_utilisateur(
            email=demande.email, nom=demande.nom, prenom=demande.prenom,
            role=Utilisateur.Role.STAGIAIRE, activer=True,
        )
        stagiaire = utilisateur.profil_stagiaire
        resultat = "cree"
    elif existant.role == Utilisateur.Role.STAGIAIRE:
        if existant.statut_compte != Utilisateur.Statut.ACTIF:
            raise RegleMetierError(
                f"Ce candidat a déjà un compte, actuellement « {existant.get_statut_compte_display()} ». "
                "Réactivez-le dans Utilisateurs avant d'accepter la demande."
            )
        stagiaire = getattr(existant, "profil_stagiaire", None) or Stagiaire.objects.create(utilisateur=existant)
        resultat = "existant"
    else:
        raise RegleMetierError(
            f"Cette adresse e-mail appartient déjà à un compte « {existant.get_role_display()} » : "
            "elle ne peut pas servir à un stagiaire."
        )

    demande.stagiaire = stagiaire
    demande.statut = DemandeStage.Statut.ACCEPTEE
    demande.save()
    return resultat


def refuser_demande(demande):
    if demande.statut != DemandeStage.Statut.EN_ATTENTE_EXAMEN:
        raise RegleMetierError("Cette demande a déjà été traitée.")
    demande.statut = DemandeStage.Statut.REFUSEE
    demande.save()

# ----- Projets -----

def verifier_modifiable(projet):
    if projet.statut == ProjetStage.Statut.ARCHIVE:
        raise RegleMetierError("Ce projet est archivé : il ne peut plus être modifié.")
    if projet.voeux.exists():
        raise RegleMetierError(
            "Des candidats ont déjà choisi ce projet : il ne peut plus être modifié. "
            "Contactez le RH si une correction est nécessaire."
        )


def enregistrer_projet(form, encadrant):
    """Crée ou modifie un projet directement disponible aux candidatures."""

    projet = form.save(commit=False)

    autres_projets = ProjetStage.objects.filter(
        encadrant=encadrant
    ).exclude(
        statut=ProjetStage.Statut.ARCHIVE
    )

    if projet.pk:
        autres_projets = autres_projets.exclude(pk=projet.pk)

    capacite_utilisee = sum(
        autres_projets.values_list("capacite_accueil", flat=True)
    )

    capacite_totale = capacite_utilisee + projet.capacite_accueil

    if capacite_totale > encadrant.capacite_accueil:
        raise RegleMetierError(
            f"La capacité totale de vos projets ({capacite_totale}) "
            f"dépasse votre capacité d'accueil ({encadrant.capacite_accueil}). "
            f"Capacité encore disponible : "
            f"{max(0, encadrant.capacite_accueil - capacite_utilisee)}."
        )

    if projet.pk is None:
        projet.encadrant = encadrant

    projet.statut = ProjetStage.Statut.VALIDE
    projet.save()

    return projet, False


def supprimer_projet(projet):
    if projet.voeux.exists():
        raise RegleMetierError(
            "Des candidats ont déjà choisi ce projet : il ne peut pas être supprimé. "
            "Contactez le RH pour l'archiver."
        )
    try:
        projet.delete()
    except ProtectedError:
        raise RegleMetierError("Ce projet est déjà utilisé : il ne peut pas être supprimé.")


def valider_projet(projet):
    if projet.statut != ProjetStage.Statut.PROPOSE:
        raise RegleMetierError("Seul un projet « Proposé » peut être validé.")
    if projet.session.statut == SessionStage.Statut.CLOTUREE:
        raise RegleMetierError("La session de ce projet est clôturée : il ne peut plus être validé.")
    projet.statut = ProjetStage.Statut.VALIDE
    projet.save(update_fields=["statut"])


def archiver_projet(projet):
    if projet.statut == ProjetStage.Statut.ARCHIVE:
        raise RegleMetierError("Ce projet est déjà archivé.")
    projet.statut = ProjetStage.Statut.ARCHIVE
    projet.save(update_fields=["statut"])