from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from finance.models import (AccordOccupation, Chambre, DepotGarantie, Etudiant,
                            Paiement, Recu)
from finance.service import generer_echeancier, mettre_a_jour_statuts, totaux_contrat

PREFIXE = "DEMO-"


class Command(BaseCommand):
    help = "Cree (ou supprime avec --reset) un jeu de donnees de demonstration."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true",
                            help="Supprime les donnees de demonstration")

    def handle(self, *args, **options):
        if options["reset"]:
            self.reset()
        else:
            self.creer()

    def reset(self):
        accords = AccordOccupation.objects.filter(numero__startswith=PREFIXE)
        nombre = accords.count()
        accords.delete()
        Etudiant.objects.filter(numero_etudiant__startswith=PREFIXE).delete()
        Chambre.objects.filter(code__startswith="D-").delete()
        self.stdout.write(self.style.WARNING(
            f"{nombre} contrat(s) de demonstration supprime(s)."))

    def creer(self):
        if AccordOccupation.objects.filter(numero__startswith=PREFIXE).exists():
            self.stdout.write(self.style.WARNING(
                "Les donnees de demonstration existent deja. "
                "Utilisez --reset pour repartir de zero."))
            return

        with transaction.atomic():
            chambre1, _ = Chambre.objects.get_or_create(
                code="D-A101", defaults={"numero": "A101"})
            chambre2, _ = Chambre.objects.get_or_create(
                code="D-A102", defaults={"numero": "A102"})

            benali, _ = Etudiant.objects.get_or_create(
                numero_etudiant="DEMO-ETU-001",
                defaults={"nom": "Benali", "prenom": "Amine"})
            haddad, _ = Etudiant.objects.get_or_create(
                numero_etudiant="DEMO-ETU-002",
                defaults={"nom": "Haddad", "prenom": "Sara"})
            zerrouki, _ = Etudiant.objects.get_or_create(
                numero_etudiant="DEMO-ETU-003",
                defaults={"nom": "Zerrouki", "prenom": "Lina"})

            aujourd_hui = date.today()

            accord1 = AccordOccupation.objects.create(
                numero="DEMO-2026-001",
                statut="ACTIF",
                date_debut=aujourd_hui - timedelta(days=70),
                date_fin=aujourd_hui + timedelta(days=110),
                loyer_convenu=Decimal("450.00"),
                periodicite="MENSUEL",
                depot_prevu=Decimal("400.00"),
                chambre=chambre1,
            )
            accord1.occupants.add(benali)

            accord2 = AccordOccupation.objects.create(
                numero="DEMO-2026-002",
                statut="ACTIF",
                date_debut=aujourd_hui - timedelta(days=40),
                date_fin=aujourd_hui + timedelta(days=140),
                loyer_convenu=Decimal("520.00"),
                periodicite="MENSUEL",
                depot_prevu=Decimal("520.00"),
                chambre=chambre2,
            )
            accord2.occupants.add(haddad, zerrouki)

            DepotGarantie.objects.create(
                accord=accord1,
                montant_initial=Decimal("400.00"),
                date_encaissement=aujourd_hui - timedelta(days=70),
                statut="ENCAISSE",
            )
            DepotGarantie.objects.create(
                accord=accord2,
                montant_initial=Decimal("520.00"),
                statut="ATTENTE_ENCAISSEMENT",
            )

            generer_echeancier(accord1)
            generer_echeancier(accord2)

            echeances = list(accord1.echeances.order_by("date_exigibilite")[:3])
            versements = [
                (echeances[0].facture, Decimal("450.00"), aujourd_hui - timedelta(days=60),
                 "Virement", "VIR-1001", "VALIDE"),
                (echeances[1].facture, Decimal("200.00"), aujourd_hui - timedelta(days=20),
                 "Carte bancaire", "CB-2204", "VALIDE"),
                (echeances[2].facture, Decimal("100.00"), aujourd_hui - timedelta(days=2),
                 "Especes", "", "EN_ATTENTE"),
            ]

            for facture, montant, quand, moyen, reference, statut in versements:
                paiement = Paiement.objects.create(
                    facture=facture, date=quand, montant=montant,
                    moyen=moyen, reference=reference, statut=statut)
                if statut == "VALIDE":
                    Recu.objects.create(
                        numero=f"REC-DEMO-{paiement.pk:04d}",
                        paiement=paiement,
                        date_emission=quand)
                mettre_a_jour_statuts(facture)

            t1 = totaux_contrat(accord1)
            t2 = totaux_contrat(accord2)

        self.stdout.write(self.style.SUCCESS("Donnees de demonstration creees."))
        self.stdout.write(f"  {accord1.numero} : {accord1.echeances.count()} echeances, "
                          f"{t1['total_du']} du, {t1['total_regle']} paye, {t1['solde']} solde")
        self.stdout.write(f"  {accord2.numero} : {accord2.echeances.count()} echeances, "
                          f"{t2['total_du']} du, {t2['total_regle']} paye, {t2['solde']} solde")
