from django.test import TestCase
from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (AccordOccupation, Chambre, Echeance, Etudiant,
                     Facture, Paiement)
from .service import mettre_a_jour_statuts, solde_restant


class SoldeFactureTests(TestCase):
    def setUp(self):
        self.chambre = Chambre.objects.create(code="A101", numero="101")
        self.etudiant = Etudiant.objects.create(
            nom="Benali", prenom="Imen", numero_etudiant="E001"
        )
        self.accord = AccordOccupation.objects.create(
            numero="ACC-001",
            statut="ACTIF",
            date_debut=timezone.localdate(),
            date_fin=timezone.localdate() + timedelta(days=300),
            loyer_convenu=Decimal("450.00"),
            periodicite="Mensuelle",
            depot_prevu=Decimal("900.00"),
            chambre=self.chambre,
        )
        self.accord.occupants.add(self.etudiant)
        self.echeance = Echeance.objects.create(
            accord=self.accord,
            date_exigibilite=timezone.localdate(),
            periode_debut=timezone.localdate(),
            periode_fin=timezone.localdate() + timedelta(days=30),
            montant_du=Decimal("450.00"),
            statut="A_VENIR",
        )
        self.facture = Facture.objects.create(
            numero="FAC-001",
            echeance=self.echeance,
            date_emission=timezone.localdate(),
            date_limite=timezone.localdate() + timedelta(days=10),
            montant_total=Decimal("450.00"),
            statut="EMISE",
        )

    def _payer(self, montant, statut="VALIDE"):
        return Paiement.objects.create(
            facture=self.facture,
            date=timezone.localdate(),
            montant=Decimal(montant),
            moyen="Virement",
            statut=statut,
        )

    def test_solde_initial(self):
        self.assertEqual(solde_restant(self.facture), Decimal("450.00"))

    def test_paiement_valide_reduit_le_solde(self):
        self._payer("200.00")
        self.assertEqual(solde_restant(self.facture), Decimal("250.00"))

    def test_paiement_en_attente_ignore(self):
        self._payer("200.00", statut="EN_ATTENTE")
        self.assertEqual(solde_restant(self.facture), Decimal("450.00"))

    def test_paiement_complet_met_a_jour_statuts(self):
        self._payer("450.00")
        mettre_a_jour_statuts(self.facture)
        self.facture.refresh_from_db()
        self.echeance.refresh_from_db()
        self.assertEqual(self.facture.statut, "REGLÉE")
        self.assertEqual(self.echeance.statut, "PAYE")

    def test_vue_detail_accessible(self):
        url = reverse("detail_accord_m3", args=[self.accord.pk])
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_vue_paiement_refuse_montant_trop_grand(self):
        url = reverse("enregistrer_paiement_m3", args=[self.facture.pk])
        reponse = self.client.post(url, {
            "date": timezone.localdate(),
            "montant": "900.00",
            "moyen": "Virement",
            "statut": "VALIDE",
        })
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(Paiement.objects.count(), 0)

# Create your tests here.
