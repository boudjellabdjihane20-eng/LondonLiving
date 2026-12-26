
import csv
from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import PaiementForm
from .models import AccordOccupation, DepotGarantie, Echeance, Facture, Paiement, Recu
from .service import (changer_statut, depot_a_restituer, echeance_en_retard,
                       generer_echeancier, ligne_facture, mettre_a_jour_statuts,
                       montant_retard_total, reste_echeance, solde_restant,
                       total_paye, transitions_possibles)

ZERO = Decimal("0.00")

def liste_accords_m3(request):
    q = request.GET.get("q", "").strip()
    statut = request.GET.get("statut", "").strip()

    accords = (
        AccordOccupation.objects.select_related("chambre")
        .prefetch_related("occupants")
        .order_by("-date_creation")
    )
    if q:
        accords = accords.filter(
            Q(numero__icontains=q)
            | Q(chambre__code__icontains=q)
            | Q(occupants__nom__icontains=q)
            | Q(occupants__prenom__icontains=q)
        ).distinct()
    if statut:
        accords = accords.filter(statut=statut)

    paginator = Paginator(accords, 6)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page_obj,
        "accords": page_obj.object_list,
        "q": q,
        "statut": statut,
        "statuts": AccordOccupation.STATUTS_ACCORD,
        "total_accords": accords.count(),
    }
    return render(request, "finance/liste_accords.html", context)

def detail_accord_m3(request, id_accord):
    accord = get_object_or_404(
        AccordOccupation.objects.select_related("chambre").prefetch_related("occupants"),
        pk=id_accord,
    )
    echeances_contrat = accord.echeances.order_by("date_exigibilite")
    factures = (
        Facture.objects.filter(echeance__accord=accord)
        .select_related("echeance")
        .prefetch_related("paiements")
        .order_by("date_limite")
    )
    lignes_factures = [ligne_facture(f) for f in factures]

    total_du = sum((l["facture"].montant_total for l in lignes_factures), ZERO)
    total_regle = sum((l["somme_payee"] for l in lignes_factures), ZERO)

    paiements = (
        Paiement.objects.filter(facture__echeance__accord=accord)
        .select_related("facture")
        .order_by("-date", "-id")
    )

    context = {
        "accord": accord,
        "echeances_contrat": echeances_contrat,
        "factures_solde": lignes_factures,
        "total_du": total_du,
        "total_regle": total_regle,
        "total_solde": total_du - total_regle,
        "paiements": paiements,
        "depot_garantie": DepotGarantie.objects.filter(accord=accord).first(),
        "transitions": transitions_possibles(accord),
        "aujourd_hui": timezone.localdate(),
    }
    return render(request, "finance/detail_accord.html", context)

def enregistrer_paiement(request, id_facture):
    facture = get_object_or_404(
        Facture.objects.select_related("echeance__accord"), pk=id_facture
    )
    restant = solde_restant(facture)

    if request.method == "POST":
        form = PaiementForm(request.POST, facture=facture)
        if form.is_valid():
            paiement = form.save(commit=False)
            paiement.facture = facture
            paiement.save()
            if paiement.statut == "VALIDE":
                Recu.objects.get_or_create(
                    paiement=paiement,
                    defaults={
                        "numero": f"REC-{paiement.pk:05d}",
                        "date_emission": paiement.date,
                    },
                )
            mettre_a_jour_statuts(facture)
            messages.success(
                request,
                f"Paiement de {paiement.montant} £ enregistré sur la facture {facture.numero}.",
            )
            return redirect("detail_accord_m3", id_accord=facture.echeance.accord_id)
    else:
        form = PaiementForm(
            facture=facture,
            initial={
                "date": timezone.localdate(),
                "montant": restant,
                "statut": "VALIDE",
            },
        )

    context = {
        "facture": facture,
        "accord": facture.echeance.accord,
        "form": form,
        "solde_restant": restant,
    }
    return render(request, "finance/paiement_form.html", context)

def contrat_imprimable_m3(request, id_accord):
    accord = get_object_or_404(
        AccordOccupation.objects.select_related("chambre").prefetch_related("occupants"),
        pk=id_accord,
    )
    context = {
        "accord": accord,
        "echeances_contrat": accord.echeances.order_by("date_exigibilite"),
        "depot_garantie": DepotGarantie.objects.filter(accord=accord).first(),
        "date_edition": timezone.localdate(),
    }
    return render(request, "finance/contrat_imprimable.html", context)

def export_factures_csv(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="factures_m3.csv"'
    response.write("\ufeff")

    writer = csv.writer(response, delimiter=";")
    writer.writerow(
        [
            "Facture", "Accord", "Date emission", "Date limite",
            "Montant total", "Montant paye", "Solde restant", "Statut",
        ]
    )

    factures = (
        Facture.objects.select_related("echeance__accord")
        .prefetch_related("paiements")
        .order_by("numero")
    )
    for facture in factures:
        ligne = ligne_facture(facture)
        writer.writerow(
            [
                facture.numero,
                facture.echeance.accord.numero,
                facture.date_emission,
                facture.date_limite,
                facture.montant_total,
                ligne["somme_payee"],
                ligne["solde_restant"],
                facture.get_statut_display(),
            ]
        )
    return response

def dashboard_m3(request):
    aujourd_hui = timezone.localdate()

    factures = (
        Facture.objects.select_related("echeance__accord")
        .prefetch_related("paiements")
        .order_by("date_limite")
    )
    lignes_factures = [ligne_facture(f) for f in factures]

    total_du = sum((l["facture"].montant_total for l in lignes_factures), ZERO)
    total_regle = sum((l["somme_payee"] for l in lignes_factures), ZERO)
    total_impaye = total_du - total_regle
    taux = (total_regle / total_du * 100) if total_du else ZERO

    echeances = Echeance.objects.select_related("accord", "facture").order_by(
        "date_exigibilite"
    )
    echeances_retard = echeances.filter(
        Q(statut="EN_RETARD")
        | (
            Q(statut__in=["A_VENIR", "PARTIELLEMENT_PAYE"])
            & Q(date_exigibilite__lt=aujourd_hui)
        )
    )
    montant_retard = montant_retard_total(aujourd_hui)

    depots = DepotGarantie.objects.select_related("accord").order_by("statut")
    total_cautions = depots.aggregate(t=Sum("montant_initial"))["t"] or ZERO

    accords = AccordOccupation.objects.all()

    context = {
        "total_du": total_du,
        "total_regle": total_regle,
        "total_impaye": total_impaye,
        "taux_recouvrement": round(taux, 1),
        "nb_retards": echeances_retard.count(),
        "montant_retard": montant_retard,
        "nb_accords": accords.count(),
        "nb_accords_actifs": accords.filter(statut="ACTIF").count(),
        "factures_solde": lignes_factures,
        "echeances": echeances,
        "echeances_retard": echeances_retard,
        "depots_garantie": depots,
        "total_cautions": total_cautions,
        "paiements_recents": Paiement.objects.select_related("facture")
        .order_by("-date", "-id")[:8],
        "aujourd_hui": aujourd_hui,
    }
    return render(request, "finance/dashboard_m3.html", context)

def changer_statut_accord_m3(request, id_accord):
    accord = get_object_or_404(AccordOccupation, pk=id_accord)
    if request.method == "POST":
        nouveau = request.POST.get("statut", "").strip()
        try:
            changer_statut(accord, nouveau)
            messages.success(
                request,
                f"Contrat {accord.numero} : statut « {accord.get_statut_display()} ».",
            )
        except ValueError as erreur:
            messages.error(request, str(erreur))
    return redirect("detail_accord_m3", id_accord=accord.pk)


def relance_m3(request, id_echeance):
    echeance = get_object_or_404(
        Echeance.objects.select_related("accord", "accord__chambre")
        .prefetch_related("accord__occupants"),
        pk=id_echeance,
    )
    facture = getattr(echeance, "facture", None)
    paye = total_paye(facture) if facture is not None else ZERO
    aujourd_hui = timezone.localdate()
    jours = (aujourd_hui - echeance.date_exigibilite).days

    context = {
        "echeance": echeance,
        "accord": echeance.accord,
        "facture": facture,
        "paye": paye,
        "reste": reste_echeance(echeance),
        "jours_retard": jours if jours > 0 else 0,
        "date_edition": aujourd_hui,
        "date_limite": aujourd_hui + timedelta(days=8),
    }
    return render(request, "finance/relance.html", context)


def etat_des_lieux_m3(request, id_accord):
    accord = get_object_or_404(
        AccordOccupation.objects.select_related("chambre").prefetch_related("occupants"),
        pk=id_accord,
    )
    type_etat = request.GET.get("type", "ENTREE").upper()
    if type_etat not in ("ENTREE", "SORTIE"):
        type_etat = "ENTREE"

    depot = DepotGarantie.objects.filter(accord=accord).first()
    context = {
        "accord": accord,
        "type_etat": type_etat,
        "libelle_type": "Entrée" if type_etat == "ENTREE" else "Sortie",
        "pieces": [
            "Chambre", "Salle de bain", "Cuisine", "Entrée / couloir",
            "Fenêtres", "Portes et serrures",
        ],
        "elements": [
            "Lit et matelas", "Armoire", "Bureau", "Chaise", "Radiateur",
            "Éclairage", "Prises électriques", "Peinture des murs",
            "Sol / moquette", "Rideaux",
        ],
        "depot_garantie": depot,
        "depot_restituable": depot_a_restituer(depot),
        "date_edition": timezone.localdate(),
    }
    return render(request, "finance/etat_des_lieux.html", context)


def generer_echeancier_m3(request, id_accord):
    accord = get_object_or_404(AccordOccupation, pk=id_accord)
    if request.method == "POST":
        nombre = generer_echeancier(accord)
        if nombre:
            messages.success(
                request,
                f"{nombre} échéance(s) et facture(s) générées pour le contrat {accord.numero}.",
            )
        else:
            messages.error(request, "Un échéancier existe déjà pour ce contrat.")
    return redirect("detail_accord_m3", id_accord=accord.pk)
