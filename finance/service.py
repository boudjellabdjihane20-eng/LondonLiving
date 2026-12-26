from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Q, Sum
from django.utils import timezone

from .models import Echeance, Facture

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


def reste_echeance(echeance):
    """Montant encore dû sur une échéance = montant dû - paiements validés."""
    facture = getattr(echeance, "facture", None)
    paye = total_paye(facture) if facture is not None else ZERO
    reste = echeance.montant_du - paye
    return reste if reste > ZERO else ZERO


def echeance_en_retard(echeance, aujourd_hui=None):
    aujourd_hui = aujourd_hui or timezone.localdate()
    if echeance.statut == "PAYE":
        return False
    return echeance.date_exigibilite < aujourd_hui and reste_echeance(echeance) > ZERO


def totaux_contrat(accord):
    du = ZERO
    regle = ZERO
    for facture in Facture.objects.filter(echeance__accord=accord).prefetch_related("paiements"):
        du += facture.montant_total
        regle += total_paye(facture)
    return {"total_du": du, "total_regle": regle, "solde": du - regle}


def montant_retard_total(aujourd_hui=None):
    """Somme des RESTES des échéances échues (et non des montants dus)."""
    aujourd_hui = aujourd_hui or timezone.localdate()
    echeances = (
        Echeance.objects.filter(
            Q(statut="EN_RETARD")
            | (
                Q(statut__in=["A_VENIR", "PARTIELLEMENT_PAYE"])
                & Q(date_exigibilite__lt=aujourd_hui)
            )
        )
        .select_related("facture")
        .prefetch_related("facture__paiements")
    )
    total = ZERO
    for echeance in echeances:
        total += reste_echeance(echeance)
    return total


def depot_a_restituer(depot, impayes=ZERO):
    """Dépôt initial - retenue - impayés du contrat, jamais négatif."""
    if depot is None:
        return ZERO
    reste = depot.montant_initial - (depot.montant_retenu or ZERO) - impayes
    return reste if reste > ZERO else ZERO


def ajouter_mois(une_date, nombre):
    mois = une_date.month - 1 + nombre
    annee = une_date.year + mois // 12
    mois = mois % 12 + 1
    jours_du_mois = [
        31,
        29 if (annee % 4 == 0 and (annee % 100 != 0 or annee % 400 == 0)) else 28,
        31, 30, 31, 30, 31, 31, 30, 31, 30, 31,
    ][mois - 1]
    return date(annee, mois, min(une_date.day, jours_du_mois))


def generer_echeancier(accord):
    """Crée une échéance + une facture par mois de contrat, avec prorata si période incomplète."""
    if Echeance.objects.filter(accord=accord).exists():
        return 0

    loyer = accord.loyer_convenu
    courant = accord.date_debut
    rang = 1
    crees = 0

    while courant <= accord.date_fin:
        suivant = ajouter_mois(courant, 1)
        periode_fin = min(suivant - timedelta(days=1), accord.date_fin)
        jours = (periode_fin - courant).days + 1

        if jours >= 28:
            montant = loyer
        else:
            montant = (loyer * jours / 30).quantize(Decimal("0.01"))

        echeance = Echeance.objects.create(
            accord=accord,
            date_exigibilite=courant,
            periode_debut=courant,
            periode_fin=periode_fin,
            montant_du=montant,
            statut="EN_RETARD" if courant < timezone.localdate() else "A_VENIR",
        )
        Facture.objects.create(
            numero=f"F-{accord.numero}-{rang:02d}",
            echeance=echeance,
            date_emission=courant,
            date_limite=courant + timedelta(days=8),
            montant_total=montant,
            statut="EMISE",
        )
        crees += 1
        rang += 1
        courant = suivant

    return crees
