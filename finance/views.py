from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import user_passes_test
from django.db.models import Sum
from .models import (AccordOccupation, Echeance, Facture,
                     Paiement, Recu, DepotGarantie)


def est_agent_financier_m3(user):
    """Vérifie si l'utilisateur est bien M3 Agent Financier"""
    if not user.is_authenticated:
        return False
    return user.groups.filter(name="M3_AGENT_FINANCIER").exists()


@user_passes_test(est_agent_financier_m3)
def liste_accords_m3(request):
    """Affiche liste de tous les contrats (accords d'occupation)"""
    accords = AccordOccupation.objects.all().order_by("-date_creation")
    context = {"accords": accords}
    return render(request, "finance/liste_accords.html", context)


@user_passes_test(est_agent_financier_m3)
def detail_accord_m3(request, id_accord):
    """Affiche détail complet d'un seul contrat"""
    accord = get_object_or_404(AccordOccupation, pk=id_accord)
    echeances_contrat = accord.echeances.all().order_by("date_exigibilite")

    factures_contrat_solde = []
    for ech in echeances_contrat:
        if hasattr(ech, "facture"):
            fact = ech.facture
            somme_payee = fact.paiements.filter(statut="VALIDE").aggregate(total=Sum("montant"))["total"] or 0
            solde_restant = fact.montant_total - somme_payee
            factures_contrat_solde.append({
                "facture": fact,
                "somme_payee": somme_payee,
                "solde_restant": solde_restant
            })
    depot = getattr(accord, "depot_garantie", None)

    context = {
        "accord": accord,
        "echeances_contrat": echeances_contrat,
        "factures_solde": factures_contrat_solde,
        "depot_garantie": depot
    }
    return render(request, "finance/detail_accord.html", context)


@user_passes_test(est_agent_financier_m3)
def dashboard_m3(request):
    """Dashboard principal M3 avec échéances retards, factures, soldes, dépôts"""
    toutes_echeances = Echeance.objects.all().order_by("-date_exigibilite")
    echeances_retard = toutes_echeances.filter(statut="EN_RETARD")
    toutes_factures = Facture.objects.all()
    tous_depots = DepotGarantie.objects.all()

    liste_factures_avec_solde = []
    for fact in toutes_factures:
        somme_payee = fact.paiements.filter(statut="VALIDE").aggregate(total=Sum("montant"))["total"] or 0
        solde_restant = fact.montant_total - somme_payee
        liste_factures_avec_solde.append({
            "facture": fact,
            "somme_payee": somme_payee,
            "solde_restant": solde_restant
        })

    context = {
        "echeances": toutes_echeances,
        "echeances_retard": echeances_retard,
        "factures_solde": liste_factures_avec_solde,
        "depots_garantie": tous_depots
    }
    return render(request, "finance/dashboard_m3.html", context)
