from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import UtilisateurChangeForm, UtilisateurCreationForm
from .models import Encadrant, Stagiaire, Utilisateur


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    add_form = UtilisateurCreationForm
    form = UtilisateurChangeForm
    model = Utilisateur

    list_display = ("email", "nom", "prenom", "role", "statut_compte")
    list_filter = ("role", "statut_compte")
    search_fields = ("email", "nom", "prenom")
    ordering = ("email",)

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Identité", {"fields": ("nom", "prenom")}),
        ("Rôle et statut", {"fields": ("role", "statut_compte", "doit_changer_mot_de_passe")}),
        ("Permissions", {"fields": ("is_staff", "is_superuser", "groups", "user_permissions")}),
    )
    add_fieldsets = (
    (None, {
        "classes": ("wide",),
        "fields": (
            "email",
            "nom",
            "prenom",
            "role",
            "statut_compte",
            "doit_changer_mot_de_passe",
            "password1",
            "password2",
        ),
    }),
)

@admin.register(Stagiaire)
class StagiaireAdmin(admin.ModelAdmin):
    list_display = ("utilisateur",)


admin.site.register(Encadrant)
