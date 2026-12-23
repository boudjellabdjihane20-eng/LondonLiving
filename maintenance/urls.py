from django.urls import path
from . import views

urlpatterns = [
    path("demandes/", views.liste_demandes, name="liste_demandes"),
    path("nouvelle-demande/", views.nouvelle_demande, name="nouvelle_demande"),
    path("demandes/<int:demande_id>/modifier/", views.modifier_statut, name="modifier_statut"),
    path("demandes/<int:demande_id>/supprimer/", views.supprimer_demande, name="supprimer_demande"),
]
