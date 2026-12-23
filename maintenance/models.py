
from django.db import models
from django.core.exceptions import ValidationError
from uuid import uuid4


class CategorieIncident(models.Model):
    libelle = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.libelle

    class Meta:
        ordering = ["libelle"]
        verbose_name = "Catégorie d'incident"
        verbose_name_plural = "Catégories d'incidents"


class Technicien(models.Model):
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    specialite = models.CharField(max_length=150)
    telephone = models.CharField(max_length=20, blank=True)
    actif = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.nom} {self.prenom}"

    class Meta:
        ordering = ["nom", "prenom"]


class Prestataire(models.Model):
    raison_sociale = models.CharField(max_length=150)
    contact = models.CharField(max_length=150)

    def __str__(self):
        return self.raison_sociale

    class Meta:
        ordering = ["raison_sociale"]


class DemandeMaintenance(models.Model):
    URGENCE_CHOICES = [
        ("FAIBLE", "Faible"),
        ("MOYENNE", "Moyenne"),
        ("HAUTE", "Haute"),
        ("CRITIQUE", "Critique"),
    ]

    STATUT_CHOICES = [
        ("NOUVELLE", "Nouvelle"),
        ("A_QUALIFIER", "À qualifier"),
        ("PLANIFIEE", "Planifiée"),
        ("EN_COURS", "En cours"),
        ("EN_ATTENTE", "En attente"),
        ("RESOLUE", "Résolue"),
        ("CLOTUREE", "Clôturée"),
        ("REJETEE", "Rejetée"),
    ]

    numero = models.CharField(max_length=20, unique=True, editable=False)
    date_creation = models.DateTimeField(auto_now_add=True)
    description = models.TextField()
    photo = models.ImageField(upload_to="maintenance/", null=True, blank=True)
    urgence = models.CharField(
        max_length=20,
        choices=URGENCE_CHOICES,
        default="MOYENNE"
    )
    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default="NOUVELLE"
    )
    categorie = models.ForeignKey(
        CategorieIncident,
        on_delete=models.PROTECT,
        related_name="demandes"
    )
    resolution = models.TextField(blank=True)
    date_resolution = models.DateTimeField(null=True, blank=True)
    confirmation_etudiant = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if not self.numero:
            self.numero = f"DM-{uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.numero} - {self.get_statut_display()}"

    class Meta:
        ordering = ["-date_creation"]
        verbose_name = "Demande de maintenance"
        verbose_name_plural = "Demandes de maintenance"


class Intervention(models.Model):
    STATUT_CHOICES = [
        ("PLANIFIEE", "Planifiée"),
        ("EN_COURS", "En cours"),
        ("TERMINEE", "Terminée"),
        ("ANNULEE", "Annulée"),
    ]

    demande = models.ForeignKey(
        DemandeMaintenance,
        on_delete=models.CASCADE,
        related_name="interventions"
    )
    technicien = models.ForeignKey(
        Technicien,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="interventions"
    )
    prestataire = models.ForeignKey(
        Prestataire,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="interventions"
    )
    date_intervention = models.DateTimeField()
    diagnostic = models.TextField(blank=True)
    actions = models.TextField(blank=True)
    duree = models.PositiveIntegerField(null=True, blank=True)
    observations = models.TextField(blank=True)
    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default="PLANIFIEE"
    )

    def clean(self):
        super().clean()

        if bool(self.technicien_id) == bool(self.prestataire_id):
            raise ValidationError(
                "Choisissez un technicien ou un prestataire, mais pas les deux."
            )

    def __str__(self):
        return f"Intervention {self.id} - {self.demande.numero}"

    class Meta:
        ordering = ["-date_intervention"]


class Indisponibilite(models.Model):
    intervention = models.ForeignKey(
        Intervention,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="indisponibilites"
    )
    date_debut = models.DateField()
    date_fin = models.DateField(null=True, blank=True)
    motif = models.TextField()

    def clean(self):
        super().clean()

        if self.date_fin and self.date_fin < self.date_debut:
            raise ValidationError(
                "La date de fin doit être postérieure à la date de début."
            )

    def __str__(self):
        return f"Indisponibilité - {self.motif[:40]}"

    class Meta:
        ordering = ["-date_debut"]
        verbose_name = "Indisponibilité"
        verbose_name_plural = "Indisponibilités"
