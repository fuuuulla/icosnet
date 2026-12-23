from django.contrib.auth.forms import (
    AuthenticationForm,
    UserChangeForm,
    UserCreationForm,
)
from django.core.exceptions import ValidationError

from .models import Utilisateur

# pour creer un utilisateur 
class UtilisateurCreationForm(UserCreationForm):
    class Meta:
        model = Utilisateur
        fields = (
            "email",
            "nom",
            "prenom",
            "role",
            "doit_changer_mot_de_passe",
        )

# pour modifier un utilisateur existant
class UtilisateurChangeForm(UserChangeForm):
    class Meta:
        model = Utilisateur
        fields = "__all__"

class ConnexionForm(AuthenticationForm):
    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Adresse e-mail ou mot de passe incorrect.",
    }

    MESSAGES_STATUT = {
        Utilisateur.Statut.EN_ATTENTE:
            "Votre compte est en attente de validation par l'équipe RH.",

        Utilisateur.Statut.SUSPENDU:
            "Votre compte est suspendu. Contactez l'équipe RH.",

        Utilisateur.Statut.DESACTIVE:
            "Votre compte a été désactivé. Contactez l'équipe RH.",
    }

    def confirm_login_allowed(self, user):
        if user.statut_compte != Utilisateur.Statut.ACTIF:
            raise ValidationError(
                self.MESSAGES_STATUT.get(
                    user.statut_compte,
                    "Connexion impossible."
                ),
                code="compte_bloque",
            )
