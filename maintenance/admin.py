from django.contrib import admin
from .models import (
    CategorieIncident,
    Technicien,
    Prestataire,
    DemandeMaintenance,
    Intervention,
    Indisponibilite
)


@admin.register(CategorieIncident)
class CategorieIncidentAdmin(admin.ModelAdmin):
    listg_display = ("libelle", "description")
    search_fields = ("libelle",)


@admin.register(Technicien)
class TechnicienAdmin(admin.ModelAdmin):
    list_display = ("nom", "prenom", "specialite", "telephone", "actif")
    list_filter = ("actif", "specialite")
    search_fields = ("nom", "prenom", "specialite")


@admin.register(Prestataire)
class PrestataireAdmin(admin.ModelAdmin):
    list_display = ("raison_sociale", "contact")
    search_fields = ("raison_sociale", "contact")


@admin.register(DemandeMaintenance)
class DemandeMaintenanceAdmin(admin.ModelAdmin):
    list_display = (
        "numero",
        "categorie",
        "urgence",
        "statut",
        "date_creation",
        "date_resolution"
    )
    list_filter = ("statut", "urgence", "categorie", "date_creation")
    search_fields = ("numero", "description", "resolution")
    readonly_fields = ("numero", "date_creation")
    ordering = ("-date_creation",)


@admin.register(Intervention)
class InterventionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "demande",
        "technicien",
        "prestataire",
        "statut",
        "date_intervention"
    )
    list_filter = ("statut", "date_intervention")
    search_fields = ("demande__numero", "diagnostic", "actions")
    ordering = ("-date_intervention",)


@admin.register(Indisponibilite)
class IndisponibiliteAdmin(admin.ModelAdmin):
    list_display = (
        "intervention",
        "date_debut",
        "date_fin",
        "motif"
    )
    list_filter = ("date_debut", "date_fin")
    search_fields = ("motif", "intervention__demande__numero")
    ordering = ("-date_debut",)
