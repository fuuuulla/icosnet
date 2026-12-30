from django.contrib import admin

from .models import DemandeStage, ProjetStage, SessionStage, Voeu


@admin.register(SessionStage)
class SessionStageAdmin(admin.ModelAdmin):
    list_display = ("nom_session", "date_debut", "date_fin", "statut")
    list_filter = ("statut",)
    actions = ["ouvrir", "cloturer"]

    @admin.action(description="Ouvrir aux candidatures")
    def ouvrir(self, request, queryset):
        queryset.update(statut=SessionStage.Statut.OUVERTE)

    @admin.action(description="Clôturer")
    def cloturer(self, request, queryset):
        queryset.update(statut=SessionStage.Statut.CLOTUREE)


@admin.register(ProjetStage)
class ProjetStageAdmin(admin.ModelAdmin):
    list_display = ("titre", "session", "encadrant", "capacite_accueil")
    list_filter = ("session",)


class VoeuInline(admin.TabularInline):
    model = Voeu
    extra = 0


@admin.register(DemandeStage)
class DemandeStageAdmin(admin.ModelAdmin):
    list_display = ("nom_complet", "email", "session", "statut", "date_soumission")
    list_filter = ("session", "statut")
    search_fields = ("nom", "prenom", "email")
    readonly_fields = ("date_soumission", "date_derniere_modification")
    inlines = [VoeuInline]