from django.db import transaction

from .models import DemandeStage, Voeu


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