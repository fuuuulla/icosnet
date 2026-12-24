from django import forms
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

class CreationRHForm(forms.Form):
    email = forms.EmailField(label="Adresse e-mail")
    nom = forms.CharField(max_length=100)
    prenom = forms.CharField(max_length=100, label="Prénom")
    role = forms.ChoiceField(choices=Utilisateur.Role.choices, label="Rôle")
    activer = forms.BooleanField(
        required=False, initial=True, label="Activer le compte immédiatement"
    )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if Utilisateur.objects.filter(email__iexact=email).exists():
            raise ValidationError("Cette adresse e-mail est déjà utilisée.")
        return email
