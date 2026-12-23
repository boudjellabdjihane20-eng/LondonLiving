
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST
from django.shortcuts import render, redirect
from .models import DemandeMaintenance, CategorieIncident
from .forms import DemandeMaintenanceForm


def liste_demandes(request):
    demandes = DemandeMaintenance.objects.select_related("categorie").all()

    categorie = request.GET.get("categorie", "")
    statut = request.GET.get("statut", "")
    urgence = request.GET.get("urgence", "")

    if categorie:
        demandes = demandes.filter(categorie_id=categorie)

    if statut:
        demandes = demandes.filter(statut=statut)

    if urgence:
        demandes = demandes.filter(urgence=urgence)

    context = {
        "demandes": demandes,
        "categories": CategorieIncident.objects.all(),
        "statuts": DemandeMaintenance.STATUT_CHOICES,
        "urgences": DemandeMaintenance.URGENCE_CHOICES,
        "total": DemandeMaintenance.objects.count(),
        "nouvelles": DemandeMaintenance.objects.filter(statut="NOUVELLE").count(),
        "en_cours": DemandeMaintenance.objects.filter(statut="EN_COURS").count(),
        "resolues": DemandeMaintenance.objects.filter(statut="RESOLUE").count(),
    }

    return render(request, "maintenance/liste_demandes.html", context)


def nouvelle_demande(request):
    if request.method == "POST":
        form = DemandeMaintenanceForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()
            return redirect("liste_demandes")
    else:
        form = DemandeMaintenanceForm()

    return render(request, "maintenance/nouvelle_demande.html", {
        "form": form
    })

@require_POST
def modifier_statut(request, demande_id):
    demande = get_object_or_404(DemandeMaintenance, id=demande_id)
    nouveau_statut = request.POST.get("statut")

    statuts_valides = dict(DemandeMaintenance.STATUT_CHOICES)

    if nouveau_statut in statuts_valides:
        demande.statut = nouveau_statut
        demande.save(update_fields=["statut"])

    return redirect("liste_demandes")


@require_POST
def supprimer_demande(request, demande_id):
    demande = get_object_or_404(DemandeMaintenance, id=demande_id)
    demande.delete()

    return redirect("liste_demandes")
