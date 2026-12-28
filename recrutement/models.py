
import uuid

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from .validators import valider_cv


def chemin_cv(instance, nom_fichier):
    # Nom aléatoire : le chemin du CV ne se devine pas
    return f"cv/{uuid.uuid4().hex}.pdf"


class SessionStage(models.Model):
    class Statut(models.TextChoices):
        EN_PREPARATION = "EN_PREPARATION", "En préparation"
        OUVERTE = "OUVERTE", "Ouverte aux candidatures"
        CLOTUREE = "CLOTUREE", "Clôturée"

    nom_session = models.CharField("nom de la session", max_length=150)
    date_debut = models.DateField("date de début")
    date_fin = models.DateField("date de fin")
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.EN_PREPARATION)

    class Meta:
        verbose_name = "session de stage"
        verbose_name_plural = "sessions de stage"
        ordering = ["-date_debut"]

    def __str__(self):
        return self.nom_session


class ProjetStage(models.Model):
    class Statut(models.TextChoices):
        PROPOSE = "PROPOSE", "Proposé (en attente de validation)"
        VALIDE = "VALIDE", "Validé (ouvert aux candidatures)"
        ARCHIVE = "ARCHIVE", "Archivé"

    # RG8 : un projet = une session + un encadrant responsable
    session = models.ForeignKey(SessionStage, on_delete=models.PROTECT, related_name="projets")
    encadrant = models.ForeignKey("accounts.Encadrant", on_delete=models.PROTECT, related_name="projets")
    titre = models.CharField(max_length=200)
    description = models.TextField()
    objectifs = models.TextField(default="")
    competences_requises = models.TextField("compétences requises", default="")
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.PROPOSE)
    capacite_accueil = models.PositiveSmallIntegerField(
        "capacité d'accueil", default=1, validators=[MinValueValidator(1)]
    )

    class Meta:
        verbose_name = "projet de stage"
        verbose_name_plural = "projets de stage"
        ordering = ["titre"]

    def __str__(self):
        return self.titre


class DemandeStage(models.Model):
    class Statut(models.TextChoices):
        EN_ATTENTE_EXAMEN = "EN_ATTENTE_EXAMEN", "En attente d'examen"
        ACCEPTEE = "ACCEPTEE", "Acceptée"
        REFUSEE = "REFUSEE", "Refusée"
        ANNULEE = "ANNULEE", "Annulée"

    session = models.ForeignKey(SessionStage, on_delete=models.PROTECT, related_name="demandes")
    # Vide jusqu'à l'acceptation : le compte stagiaire n'existe pas encore
    stagiaire = models.ForeignKey(
        "accounts.Stagiaire", null=True, blank=True,
        on_delete=models.PROTECT, related_name="demandes",
    )

    # Identité du candidat (avant la création de son compte)
    nom = models.CharField(max_length=100)
    prenom = models.CharField("prénom", max_length=100)
    email = models.EmailField("e-mail")

    informations_academiques = models.TextField("informations académiques")
    competences = models.TextField("profil et compétences clés")
    cv = models.FileField("CV (PDF)", upload_to=chemin_cv, validators=[valider_cv])

    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.EN_ATTENTE_EXAMEN)
    date_soumission = models.DateTimeField(auto_now_add=True)
    date_derniere_modification = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "demande de stage"
        verbose_name_plural = "demandes de stage"
        ordering = ["-date_soumission"]
        constraints = [
            # RG4 : une seule demande par session (avant l'acceptation, le candidat est identifié par son e-mail)
            models.UniqueConstraint(fields=["email", "session"], name="demande_unique_email_session"),
            models.UniqueConstraint(
                fields=["stagiaire", "session"], condition=Q(stagiaire__isnull=False),
                name="demande_unique_stagiaire_session",
            ),
        ]

    @property
    def nom_complet(self):
        return f"{self.prenom} {self.nom}"

    def __str__(self):
        return f"{self.nom_complet} · {self.session}"


class Voeu(models.Model):
    # Composition : un vœu n'existe que dans sa demande
    demande = models.ForeignKey(DemandeStage, on_delete=models.CASCADE, related_name="voeux")
    projet = models.ForeignKey(ProjetStage, on_delete=models.PROTECT, related_name="voeux")
    ordre_preference = models.PositiveSmallIntegerField(
        "rang", validators=[MinValueValidator(1), MaxValueValidator(3)]
    )

    class Meta:
        verbose_name = "vœu"
        verbose_name_plural = "vœux"
        ordering = ["demande", "ordre_preference"]
        constraints = [
            models.UniqueConstraint(fields=["demande", "ordre_preference"], name="voeu_rang_unique"),
            models.UniqueConstraint(fields=["demande", "projet"], name="voeu_projet_unique"),
            models.CheckConstraint(
                condition=Q(ordre_preference__gte=1) & Q(ordre_preference__lte=3),
                name="voeu_rang_entre_1_et_3",
            ),
        ]

    def __str__(self):
        return f"Vœu {self.ordre_preference} : {self.projet}"