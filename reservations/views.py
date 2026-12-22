
from django.shortcuts import render
from .forms import RechercheChambreForm


def recherche_chambres(request):
    form = RechercheChambreForm(request.GET or None)

    resultats = []

    if request.GET and form.is_valid():
        criteres = form.cleaned_data

        # La recherche dans la base de données sera ajoutée
        # après la création des modèles par M1.

    return render(
        request,
        'reservations/recherche.html',
        {
            'form': form,
            'resultats': resultats,
        }
    )

# Create your views here.
