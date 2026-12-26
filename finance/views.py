

import csv
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import PaiementForm
from .models import (AccordOccupation, DepotGarantie, Echeance, EtatDesLieux,
                     Facture, LigneEtatDesLieux, Paiement, Recu)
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
        "etats_des_lieux": accord.etats_des_lieux.prefetch_related("lignes"),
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

LIGNES_ETAT_DES_LIEUX = [
    ("Chambre", "État général de la pièce"),
    ("Chambre", "Lit et matelas"),
    ("Chambre", "Armoire"),
    ("Chambre", "Bureau"),
    ("Chambre", "Chaise"),
    ("Chambre", "Radiateur"),
    ("Chambre", "Éclairage"),
    ("Chambre", "Prises électriques"),
    ("Chambre", "Peinture des murs"),
    ("Chambre", "Sol / moquette"),
    ("Chambre", "Rideaux"),
    ("Salle de bain", "État général de la pièce"),
    ("Cuisine", "État général de la pièce"),
    ("Entrée / couloir", "État général de la pièce"),
    ("Fenêtres", "Vitrage et fermeture"),
    ("Portes et serrures", "Ouverture et clé"),
]

def _date_saisie(valeur):
    try:
        return datetime.strptime(valeur, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return timezone.localdate()

def _entier_saisi(valeur):
    try:
        return max(int(valeur), 0)
    except (TypeError, ValueError):
        return 0

def _montant_saisi(valeur):
    try:
        montant = Decimal(valeur)
    except (TypeError, InvalidOperation):
        return ZERO
    return montant if montant > 0 else ZERO

def etat_des_lieux_m3(request, id_accord):
    accord = get_object_or_404(
        AccordOccupation.objects.select_related("chambre").prefetch_related("occupants"),
        pk=id_accord,
    )
    type_etat = (request.POST.get("type_etat") or request.GET.get("type") or "ENTREE").upper()
    if type_etat not in ("ENTREE", "SORTIE"):
        type_etat = "ENTREE"

    constat = None
    id_constat = request.POST.get("constat") or request.GET.get("constat")
    if id_constat:
        constat = EtatDesLieux.objects.filter(pk=id_constat, accord=accord).first()

    depot = DepotGarantie.objects.filter(accord=accord).first()

    if request.method == "POST":
        date_constat = _date_saisie(request.POST.get("date_constat"))
        constat, cree = EtatDesLieux.objects.update_or_create(
            accord=accord,
            type_etat=type_etat,
            date_constat=date_constat,
            defaults={
                "releve_electricite": (request.POST.get("releve_electricite") or "").strip()[:30],
                "releve_eau": (request.POST.get("releve_eau") or "").strip()[:30],
                "nb_cles": _entier_saisi(request.POST.get("nb_cles")),
                "observations": (request.POST.get("observations") or "").strip(),
                "signe_bailleur": request.POST.get("signe_bailleur") == "on",
                "signe_locataire": request.POST.get("signe_locataire") == "on",
            },
        )
        constat.lignes.all().delete()
        for index, (piece, element) in enumerate(LIGNES_ETAT_DES_LIEUX, start=1):
            etat = request.POST.get(f"etat_{index}", "CONFORME")
            if etat not in ("CONFORME", "DEGRADE", "ABSENT"):
                etat = "CONFORME"
            LigneEtatDesLieux.objects.create(
                etat_des_lieux=constat,
                piece=piece,
                element=element,
                etat=etat,
                commentaire=(request.POST.get(f"commentaire_{index}") or "").strip()[:200],
                montant_estime=_montant_saisi(request.POST.get(f"montant_{index}")),
            )
        if type_etat == "SORTIE" and depot is not None:
            impayes = sum((reste_echeance(ech) for ech in accord.echeances.all()), ZERO)
            depot.montant_retenu = constat.total_dommages
            depot.montant_restitue = depot_a_restituer(depot, impayes)
            if not depot.motif_retenue:
                depot.motif_retenue = "Dommages constatés sortie du {}".format(
                    date_constat.strftime("%d/%m/%Y")
                )
            depot.save(update_fields=["montant_retenu", "montant_restitue", "motif_retenue"])

        messages.success(
            request,
            "État des lieux ({}) du {} enregistré : {} ligne(s), {:.2f} £ de dommages.".format(
                "entrée" if type_etat == "ENTREE" else "sortie",
                date_constat.strftime("%d/%m/%Y"),
                constat.lignes.count(),
                constat.total_dommages,
            ),
        )
        return redirect("detail_accord_m3", id_accord=accord.pk)

    enregistrees = {}
    if constat:
        enregistrees = {(ligne.piece, ligne.element): ligne for ligne in constat.lignes.all()}

    lignes = []
    piece_precedente = None
    for index, (piece, element) in enumerate(LIGNES_ETAT_DES_LIEUX, start=1):
        existante = enregistrees.get((piece, element))
        lignes.append({
            "index": index,
            "piece": piece,
            "element": element,
            "nouvelle_piece": piece != piece_precedente,
            "etat": existante.etat if existante else "CONFORME",
            "commentaire": existante.commentaire if existante else "",
            "montant": existante.montant_estime if existante else ZERO,
        })
        piece_precedente = piece

    depot = DepotGarantie.objects.filter(accord=accord).first()
    impayes = sum((reste_echeance(ech) for ech in accord.echeances.all()), ZERO)
    context = {
        "accord": accord,
        "type_etat": type_etat,
        "libelle_type": "Entrée" if type_etat == "ENTREE" else "Sortie",
        "constat": constat,
        "lignes": lignes,
        "depot_garantie": depot,
        "depot_restituable": depot_a_restituer(depot, impayes),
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

def comparer_etats_des_lieux_m3(request, id_accord):
    accord = get_object_or_404(
        AccordOccupation.objects.select_related("chambre").prefetch_related("occupants"),
        pk=id_accord,
    )
    entree = accord.etats_des_lieux.filter(type_etat="ENTREE").order_by("-date_constat").first()
    sortie = accord.etats_des_lieux.filter(type_etat="SORTIE").order_by("-date_constat").first()

    reference = {}
    if entree:
        reference = {(ligne.piece, ligne.element): ligne for ligne in entree.lignes.all()}

    lignes = []
    if sortie:
        for ligne in sortie.lignes.all():
            avant = reference.get((ligne.piece, ligne.element))
            lignes.append({
                "piece": ligne.piece,
                "element": ligne.element,
                "avant": avant.get_etat_display() if avant else "—",
                "apres": ligne.get_etat_display(),
                "change": bool(avant) and avant.etat != ligne.etat,
                "commentaire": ligne.commentaire,
                "montant": ligne.montant_estime,
            })

    depot = DepotGarantie.objects.filter(accord=accord).first()
    impayes = sum((reste_echeance(ech) for ech in accord.echeances.all()), ZERO)
    return render(request, "finance/comparaison_etats.html", {
        "accord": accord,
        "entree": entree,
        "sortie": sortie,
        "lignes": lignes,
        "nb_changes": len([ligne for ligne in lignes if ligne["change"]]),
        "total_dommages": sortie.total_dommages if sortie else ZERO,
        "depot": depot,
        "restitution": depot_a_restituer(depot, impayes),
    })

def cloture_dossier_m3(request, id_accord):
    accord = get_object_or_404(AccordOccupation, pk=id_accord)
    entree = accord.etats_des_lieux.filter(type_etat="ENTREE").order_by("-date_constat").first()
    sortie = accord.etats_des_lieux.filter(type_etat="SORTIE").order_by("-date_constat").first()
    depot = DepotGarantie.objects.filter(accord=accord).first()
    impayes = sum((reste_echeance(ech) for ech in accord.echeances.all()), ZERO)

    controles = [
        {"libelle": "État des lieux d'entrée enregistré", "ok": entree is not None},
        {"libelle": "État des lieux de sortie enregistré", "ok": sortie is not None},
        {"libelle": "Clés remises au départ", "ok": sortie is not None and sortie.nb_cles > 0},
        {"libelle": "Sortie signée par les deux parties",
         "ok": sortie is not None and sortie.signe_bailleur and sortie.signe_locataire},
        {"libelle": "Aucune échéance impayée", "ok": impayes <= ZERO},
        {"libelle": "Dépôt de garantie traité",
         "ok": depot is None or depot.montant_restitue is not None},
    ]
    pret = all(controle["ok"] for controle in controles)

    if request.method == "POST":
        if not pret:
            messages.error(request, "Clôture impossible : des contrôles ne sont pas satisfaits.")
        elif accord.statut == "TERMINE":
            messages.info(request, "Ce dossier est déjà clôturé.")
        else:
            try:
                changer_statut(accord, "TERMINE")
            except ValueError as erreur:
                messages.error(request, str(erreur))
            else:
                messages.success(request, f"Dossier {accord.numero} clôturé.")
                return redirect("detail_accord_m3", id_accord=accord.pk)

    return render(request, "finance/cloture.html", {
        "accord": accord,
        "controles": controles,
        "pret": pret,
        "impayes": impayes,
        "depot": depot,
        "sortie": sortie,
    })

def journal_factures_m3(request):
    q = request.GET.get("q", "").strip()
    statut = request.GET.get("statut", "").strip()
    du = request.GET.get("du", "").strip()
    au = request.GET.get("au", "").strip()

    factures = (
        Facture.objects.select_related("echeance__accord__chambre")
        .prefetch_related("echeance__accord__occupants", "paiements")
        .order_by("-date_limite")
    )
    if q:
        factures = factures.filter(
            Q(numero__icontains=q)
            | Q(echeance__accord__numero__icontains=q)
            | Q(echeance__accord__occupants__nom__icontains=q)
            | Q(echeance__accord__occupants__prenom__icontains=q)
            | Q(echeance__accord__chambre__code__icontains=q)
        ).distinct()
    if statut:
        factures = factures.filter(statut=statut)
    if du:
        factures = factures.filter(date_limite__gte=_date_saisie(du))
    if au:
        factures = factures.filter(date_limite__lte=_date_saisie(au))

    lignes = [ligne_facture(facture) for facture in factures]
    total = sum((ligne["facture"].montant_total for ligne in lignes), ZERO)
    regle = sum((ligne["somme_payee"] for ligne in lignes), ZERO)
    page = Paginator(lignes, 25).get_page(request.GET.get("page"))

    return render(request, "finance/journal_factures.html", {
        "page": page,
        "q": q,
        "statut": statut,
        "du": du,
        "au": au,
        "statuts": Facture._meta.get_field("statut").choices,
        "total": total,
        "regle": regle,
        "solde": total - regle,
    })

def facture_imprimable_m3(request, id_facture):
    facture = get_object_or_404(
        Facture.objects.select_related("echeance__accord__chambre")
        .prefetch_related("echeance__accord__occupants"),
        pk=id_facture,
    )
    paiements = facture.paiements.filter(statut="VALIDE").order_by("date")
    regle = sum((paiement.montant for paiement in paiements), ZERO)
    return render(request, "finance/facture_imprimable.html", {
        "facture": facture,
        "accord": facture.echeance.accord,
        "paiements": paiements,
        "regle": regle,
        "solde": facture.montant_total - regle,
        "aujourd_hui": timezone.localdate(),
    })

def annuler_paiement_m3(request, id_paiement):
    paiement = get_object_or_404(
        Paiement.objects.select_related("facture__echeance"), pk=id_paiement
    )
    if request.method == "POST":
        if paiement.statut == "ANNULE":
            messages.info(request, "Ce paiement est déjà annulé.")
        else:
            paiement.statut = "ANNULE"
            paiement.save(update_fields=["statut"])
            mettre_a_jour_statuts(paiement.facture)
            messages.success(
                request,
                "Paiement de {} £ du {} annulé : le reçu et l'historique sont conservés.".format(
                    paiement.montant, paiement.date.strftime("%d/%m/%Y")
                ),
            )
        return redirect("detail_accord_m3", id_accord=paiement.facture.echeance.accord_id)

    return render(request, "finance/annuler_paiement.html", {
        "paiement": paiement,
        "facture": paiement.facture,
    })

def quittance_imprimable_m3(request, id_recu):
    recu = get_object_or_404(
        Recu.objects.select_related("paiement__facture__echeance__accord__chambre")
        .prefetch_related("paiement__facture__echeance__accord__occupants"),
        pk=id_recu,
    )
    paiement = recu.paiement
    facture = paiement.facture
    return render(request, "finance/quittance_imprimable.html", {
        "recu": recu,
        "paiement": paiement,
        "facture": facture,
        "accord": facture.echeance.accord,
        "aujourd_hui": timezone.localdate(),
    })