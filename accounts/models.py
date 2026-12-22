from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models

from .managers import UtilisateurManager


class Utilisateur(AbstractUser):
    class Role(models.TextChoices):
        RH_ADMIN = "RH_ADMIN", "RH / Administrateur"
        ENCADRANT = "ENCADRANT", "Encadrant"
        STAGIAIRE = "STAGIAIRE", "Stagiaire"

    class Statut(models.TextChoices):
        EN_ATTENTE = "EN_ATTENTE", "En attente de validation"
        ACTIF = "ACTIF", "Actif"
        SUSPENDU = "SUSPENDU", "Suspendu"
        DESACTIVE = "DESACTIVE", "Désactivé"

    # On remplace username / first_name / last_name par email / nom / prenom
    username = None
    first_name = None
    last_name = None

    email = models.EmailField("e-mail", unique=True)
    nom = models.CharField(max_length=100)
    prenom = models.CharField("prénom", max_length=100)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STAGIAIRE)
    statut_compte = models.CharField(
        max_length=20, choices=Statut.choices, default=Statut.EN_ATTENTE
    )
    doit_changer_mot_de_passe = models.BooleanField(default=True)

    objects = UtilisateurManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nom", "prenom"]

    class Meta:
        verbose_name = "utilisateur"
        verbose_name_plural = "utilisateurs"

    def save(self, *args, **kwargs):
        # RG2 : seul un compte « Actif » peut se connecter
        self.is_active = self.statut_compte == self.Statut.ACTIF
        super().save(*args, **kwargs)

    @property
    def nom_complet(self):
        return f"{self.prenom} {self.nom}"

    def get_full_name(self):
        return self.nom_complet

    def get_short_name(self):
        return self.prenom

    def __str__(self):
        return f"{self.nom_complet} ({self.get_role_display()})"


class Encadrant(models.Model):
    """Profil de l'utilisateur ayant le rôle Encadrant."""

    utilisateur = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profil_encadrant",
    )
    experience = models.TextField(blank=True)
    competences = models.TextField(blank=True)
    capacite_accueil = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"Encadrant : {self.utilisateur.nom_complet}"


class Stagiaire(models.Model):
    """Profil du stagiaire. Le diagramme ne lui donne aucun attribut propre :
    les informations académiques sont dans DemandeStage."""

    utilisateur = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profil_stagiaire",
    )

    def __str__(self):
        return f"Stagiaire : {self.utilisateur.nom_complet}"