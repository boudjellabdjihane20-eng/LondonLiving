from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

ZERO = Decimal("0.00")

def total_paye(facture):
    total = facture.paiements.filter(statut="VALIDE").aggregate(t=Sum("montant"))["t"]
    return total or ZERO

def solde_restant(facture):
    return facture.montant_total - total_paye(facture)

def ligne_facture(facture):
    paye = sum(
        (p.montant for p in facture.paiements.all() if p.statut == "VALIDE"),
        ZERO,
    )
    return {
        "facture": facture,
        "somme_payee": paye,
        "solde_restant": facture.montant_total - paye,
    }

def mettre_a_jour_statuts(facture):
    paye = total_paye(facture)
    if paye >= facture.montant_total:
        facture.statut = "REGLÉE"
    elif paye > ZERO:
        facture.statut = "PARTIELLEMENT_REGLÉE"
    facture.save(update_fields=["statut"])

    echeance = facture.echeance
    if paye >= echeance.montant_du:
        echeance.statut = "PAYE"
    elif paye > ZERO:
        echeance.statut = "PARTIELLEMENT_PAYE"
    elif echeance.date_exigibilite < timezone.localdate():
        echeance.statut = "EN_RETARD"
    else:
        echeance.statut = "A_VENIR"
    echeance.save(update_fields=["statut"])
    return facture

TRANSITIONS_BAIL = {
    "BROUILLON": ["ENVOYE", "ANNULE"],
    "ENVOYE": ["ACCEPTE", "ANNULE"],
    "ACCEPTE": ["ACTIF", "ANNULE"],
    "ACTIF": ["TERMINE", "ANNULE"],
    "TERMINE": [],
    "ANNULE": [],
}

def transitions_possibles(accord):
    return [
        (code, libelle)
        for code, libelle in accord.STATUTS_ACCORD
        if code in TRANSITIONS_BAIL.get(accord.statut, [])
    ]

def changer_statut(accord, nouveau):
    if nouveau not in TRANSITIONS_BAIL.get(accord.statut, []):
        raise ValueError(
            f"Transition {accord.statut} → {nouveau} interdite."
        )
    accord.statut = nouveau
    maintenant = timezone.now()
    if nouveau == "ENVOYE":
        accord.date_envoi = maintenant
    elif nouveau == "ACCEPTE":
        accord.date_acceptation = maintenant
    accord.save(update_fields=["statut", "date_envoi", "date_acceptation"])
    return accord
