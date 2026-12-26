from django.urls import path
from django.views.generic import RedirectView

from . import views

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="liste_accords_m3", permanent=False)),
    path("accords/", views.liste_accords_m3, name="liste_accords_m3"),
    path("accords/<int:id_accord>/", views.detail_accord_m3, name="detail_accord_m3"),
    path("accords/<int:id_accord>/contrat/", views.contrat_imprimable_m3, name="contrat_imprimable_m3"),
    path("accords/<int:id_accord>/etat-des-lieux/", views.etat_des_lieux_m3, name="etat_des_lieux_m3"),
    path("accords/<int:id_accord>/echeancier/", views.generer_echeancier_m3, name="generer_echeancier_m3"),
    path("factures/<int:id_facture>/paiement/", views.enregistrer_paiement, name="enregistrer_paiement_m3"),
    path("echeances/<int:id_echeance>/relance/", views.relance_m3, name="relance_m3"),
    path("export/factures.csv", views.export_factures_csv, name="export_factures_csv_m3"),
    path("dashboard/", views.dashboard_m3, name="dashboard_m3"),
    path("accords/<int:id_accord>/statut/", views.changer_statut_accord_m3, name="changer_statut_accord_m3"),

]
