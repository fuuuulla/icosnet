from smtplib import SMTPException
import secrets

from django.conf import settings
from django.core.mail import send_mail

from django.db import transaction
from django.db.models import ProtectedError
from django.urls import reverse

from .models import Encadrant, Stagiaire, Utilisateur

# Sans les caractères qui se confondent (0/O, 1/l/I)
ALPHABET = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class RegleMetierError(Exception):
    """Une règle de gestion empêche l'opération demandée."""


def generer_mot_de_passe(longueur=12):
    while True:
        mdp = "".join(secrets.choice(ALPHABET) for _ in range(longueur))
        if any(c.islower() for c in mdp) and any(c.isupper() for c in mdp) and any(c.isdigit() for c in mdp):
            return mdp


def envoyer_identifiants(utilisateur, mot_de_passe):
    lien = settings.SITE_URL + reverse("accounts:login")
    send_mail(
        subject="Vos identifiants ICOSNET Pilotage",
        message=(
            f"Bonjour {utilisateur.prenom},\n\n"
            "Un compte a été créé pour vous sur ICOSNET Pilotage.\n\n"
            f"Identifiant : {utilisateur.email}\n"
            f"Mot de passe temporaire : {mot_de_passe}\n\n"
            f"Connectez-vous ici : {lien}\n"
            "Vous devrez choisir un nouveau mot de passe dès votre première connexion.\n"
        ),
        from_email=None,
        recipient_list=[utilisateur.email],
    )


def est_dernier_rh_actif(utilisateur):
    """RG2 : vrai si c'est le seul compte RH/Admin encore actif."""
    if utilisateur.role != Utilisateur.Role.RH_ADMIN or utilisateur.statut_compte != Utilisateur.Statut.ACTIF:
        return False
    autres = Utilisateur.objects.filter(
        role=Utilisateur.Role.RH_ADMIN, statut_compte=Utilisateur.Statut.ACTIF
    ).exclude(pk=utilisateur.pk)
    return not autres.exists()



def creer_utilisateur(email, nom, prenom, role, activer=True):
    mot_de_passe = generer_mot_de_passe()

    try:
        with transaction.atomic():
            utilisateur = Utilisateur.objects.create_user(
                email=email,
                password=mot_de_passe,
                nom=nom,
                prenom=prenom,
                role=role,
                statut_compte=(
                    Utilisateur.Statut.ACTIF
                    if activer
                    else Utilisateur.Statut.EN_ATTENTE
                ),
                doit_changer_mot_de_passe=True,
            )

            # Création du profil lié au rôle
            if role == Utilisateur.Role.ENCADRANT:
                Encadrant.objects.create(utilisateur=utilisateur)

            elif role == Utilisateur.Role.STAGIAIRE:
                Stagiaire.objects.create(utilisateur=utilisateur)

            # Envoi des identifiants avant la validation de la transaction
            envoyer_identifiants(utilisateur, mot_de_passe)

    except (SMTPException, OSError) as erreur:
        raise RegleMetierError(
            "L'e-mail n'a pas pu être envoyé : le compte n'a pas été créé. "
            "Vérifiez la configuration e-mail, puis réessayez."
        ) from erreur

    return utilisateur

def changer_statut(acteur, cible, nouveau_statut):
    if cible.pk == acteur.pk:
        raise RegleMetierError("Vous ne pouvez pas modifier le statut de votre propre compte.")
    if nouveau_statut != Utilisateur.Statut.ACTIF and est_dernier_rh_actif(cible):
        raise RegleMetierError(
            "Opération refusée : c'est le dernier compte RH/Admin actif, "
            "il ne peut être ni suspendu ni désactivé."
        )
    cible.statut_compte = nouveau_statut
    cible.save()  # save() met aussi à jour is_active (RG2)


def supprimer_utilisateur(acteur, cible):
    """RG3 : suppression d'un compte, avec les protections demandées."""

    if cible.pk == acteur.pk:
        raise RegleMetierError(
            "Vous ne pouvez pas supprimer votre propre compte."
        )

    if est_dernier_rh_actif(cible):
        raise RegleMetierError(
            "Opération refusée : c'est le dernier compte RH/Admin actif, "
            "il ne peut pas être supprimé."
        )

    try:
        with transaction.atomic():
            cible.delete()

    except ProtectedError:
        raise RegleMetierError(
            "Ce compte est lié à des données qui doivent être conservées "
            "(projets, demandes, stages, attestations…). "
            "Désactivez-le plutôt que de le supprimer."
        )
