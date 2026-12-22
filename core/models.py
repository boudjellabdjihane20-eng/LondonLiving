from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError


class Ville(models.Model):
    nom = models.CharField(max_length=100)
    code_postal = models.CharField(max_length=20)

    def __str__(self):
        return self.nom


class TypeChambre(models.Model):
    libelle = models.CharField(max_length=50)
    nb_pieces = models.PositiveIntegerField()
    surface = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )
    prix_base = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    def __str__(self):
        return self.libelle


class Residence(models.Model):
    nom = models.CharField(max_length=100)
    adresse = models.CharField(max_length=255)
    ville = models.ForeignKey(
        Ville,
        on_delete=models.PROTECT,
        related_name="residences"
    )

    def __str__(self):
        return self.nom


class Batiment(models.Model):
    nom = models.CharField(max_length=50)
    nb_etages = models.PositiveIntegerField()
    ascenseur = models.BooleanField(default=False)
    residence = models.ForeignKey(
        Residence,
        on_delete=models.CASCADE,
        related_name="batiments"
    )

    def __str__(self):
        return f"{self.residence.nom} - Bâtiment {self.nom}"


class Etage(models.Model):
    numero = models.PositiveIntegerField()
    batiment = models.ForeignKey(
        Batiment,
        on_delete=models.CASCADE,
        related_name="etages"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["batiment", "numero"],
                name="unique_etage_par_batiment"
            )
        ]

    def __str__(self):
        return f"Étage {self.numero} - {self.batiment.nom}"


class Chambre(models.Model):
    STATUTS = [
        ("LIBRE", "Libre"),
        ("OCCUPEE", "Occupée"),
        ("MAINTENANCE", "En maintenance"),
        ("RESERVEE", "Réservée"),
    ]

    numero = models.CharField(max_length=20)
    surface = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )
    etage = models.ForeignKey(
        Etage,
        on_delete=models.CASCADE,
        related_name="chambres"
    )
    type = models.ForeignKey(
        TypeChambre,
        on_delete=models.PROTECT,
        related_name="chambres"
    )
    statut = models.CharField(
        max_length=20,
        choices=STATUTS,
        default="LIBRE"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["etage", "numero"],
                name="unique_chambre_par_etage"
            )
        ]

    def __str__(self):
        return f"Chambre {self.numero} - {self.etage}"


class Tarif(models.Model):
    montant = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    date_debut = models.DateField()
    date_fin = models.DateField(null=True, blank=True)
    type = models.ForeignKey(
        TypeChambre,
        on_delete=models.CASCADE,
        related_name="tarifs"
    )

    def clean(self):
        super().clean()

        if self.date_fin and self.date_fin < self.date_debut:
            raise ValidationError({
                "date_fin": "La date de fin doit être postérieure à la date de début."
            })

    def __str__(self):
        return f"{self.montant} - {self.type.libelle}"
