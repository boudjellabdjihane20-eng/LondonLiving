from django.db import models


class Chambre(models.Model):
    code = models.CharField(max_length=20, unique=True)
    numero = models.CharField(max_length=10)
    def __str__(self):
        return f"Chambre {self.code}"


class Etudiant(models.Model):
    nom = models.CharField(max_length=50)
    prenom = models.CharField(max_length=50)
    numero_etudiant = models.CharField(max_length=30, unique=True)

    def __str__(self):
        return f"{self.prenom} {self.nom}"


class AccordOccupation(models.Model):
    """Contrat de location entre l'entreprise et les étudiants"""
    STATUTS_ACCORD = [
        ("BROUILLON", "Brouillon"),
        ("ENVOYE", "Envoyé"),
        ("ACCEPTE", "Accepté"),
        ("ACTIF", "Actif"),
        ("TERMINE", "Terminé"),
        ("ANNULE", "Annulé"),
    ]
    numero = models.CharField(max_length=30, unique=True, verbose_name="Numéro accord")
    statut = models.CharField(max_length=20, choices=STATUTS_ACCORD)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_envoi = models.DateTimeField(null=True, blank=True)
    date_acceptation = models.DateTimeField(null=True, blank=True)
    date_debut = models.DateField(verbose_name="Date début contrat")
    date_fin = models.DateField(verbose_name="Date fin contrat")
    loyer_convenu = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Loyer convenu (£)")
    periodicite = models.CharField(max_length=20, verbose_name="Périodicité")
    depot_prevu = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Dépôt garantie prévu (£)")

    # ===== CES CHAMPS SONT BIEN A L'INTERIEUR DE AccordOccupation =====
    chambre = models.ForeignKey("Chambre", on_delete=models.PROTECT)
    occupants = models.ManyToManyField("Etudiant", related_name="liste_accords")

    def __str__(self):
        return f"Accord n°{self.numero} | {self.get_statut_display()}"


class Echeance(models.Model):
    """Chaque période de loyer à payer par l'étudiant"""
    STATUTS_ECHEANCE = [
        ("A_VENIR", "À venir"),
        ("EN_RETARD", "En retard"),
        ("PARTIELLEMENT_PAYE", "Partiellement payé"),
        ("PAYE", "Payé"),
    ]
    accord = models.ForeignKey(AccordOccupation, on_delete=models.CASCADE, related_name="echeances")
    date_exigibilite = models.DateField(verbose_name="Date d'exigibilité")
    periode_debut = models.DateField()
    periode_fin = models.DateField()
    montant_du = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Montant dû (£)")
    statut = models.CharField(max_length=30, choices=STATUTS_ECHEANCE)

    def __str__(self):
        return f"Echéance {self.date_exigibilite} | {self.get_statut_display()}"


class Facture(models.Model):
    """Document de facturation lié à une échéance"""
    STATUTS_FACTURE = [
        ("BROUILLON", "Brouillon"),
        ("EMISE", "Emise"),
        ("PARTIELLEMENT_REGLÉE", "Partiellement réglée"),
        ("REGLÉE", "Réglée"),
        ("ANNULEE", "Annulée"),
    ]
    numero = models.CharField(max_length=30, unique=True, verbose_name="Numéro facture")
    echeance = models.OneToOneField(Echeance, on_delete=models.CASCADE, related_name="facture")
    date_emission = models.DateField()
    date_limite = models.DateField()
    montant_total = models.DecimalField(max_digits=12, decimal_places=2)
    statut = models.CharField(max_length=30, choices=STATUTS_FACTURE)

    def __str__(self):
        return f"Facture n°{self.numero}"


class Paiement(models.Model):
    """Enregistrement d'un versement fait par un étudiant"""
    STATUTS_PAIEMENT = [
        ("EN_ATTENTE", "En attente validation"),
        ("VALIDE", "Validé"),
        ("ANNULE", "Annulé"),
    ]
    facture = models.ForeignKey(Facture, on_delete=models.CASCADE, related_name="paiements")
    date = models.DateField(verbose_name="Date paiement")
    montant = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Montant payé (£)")
    moyen = models.CharField(max_length=40, verbose_name="Moyen de paiement")
    reference = models.CharField(max_length=50, blank=True, verbose_name="Référence bancaire")
    statut = models.CharField(max_length=25, choices=STATUTS_PAIEMENT)

    def __str__(self):
        return f"Paiement {self.montant}£ | {self.get_statut_display()}"


class Recu(models.Model):
    """Reçu généré après validation d'un paiement"""
    numero = models.CharField(max_length=30, unique=True, verbose_name="Numéro reçu")
    paiement = models.OneToOneField(Paiement, on_delete=models.CASCADE)
    date_emission = models.DateField()
    fichier_pdf = models.CharField(max_length=250, blank=True)

    def __str__(self):
        return f"Reçu n°{self.numero}"


class DepotGarantie(models.Model):
    """Suivi de la caution, séparé des loyers"""
    STATUTS_DEPOT = [
        ("ATTENTE_ENCAISSEMENT", "Attente encaissement"),
        ("ENCAISSE", "Encaissé"),
        ("PARTIELLEMENT_RESTITUE", "Partiellement restitué"),
        ("TOTALEMENT_RESTITUE", "Totalement restitué"),
        ("RETIENU", "Totalement retenu"),
    ]
    accord = models.OneToOneField(AccordOccupation, on_delete=models.CASCADE, related_name="depot_garantie")
    montant_initial = models.DecimalField(max_digits=12, decimal_places=2)
    date_encaissement = models.DateField(null=True, blank=True)
    montant_restitue = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    montant_retenu = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    date_restitution = models.DateField(null=True, blank=True)
    motif_retenue = models.TextField(blank=True)
    statut = models.CharField(max_length=35, choices=STATUTS_DEPOT)

    def __str__(self):
        return f"Dépôt garantie accord {self.accord.numero}"
