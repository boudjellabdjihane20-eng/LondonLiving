
from django.shortcuts import render
from .forms import RechercheChambreForm
from .forms import CandidatureForm, PreferenceLogementForm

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


def creer_candidature(request):

    if request.method == 'POST':
        candidature_form = CandidatureForm(request.POST)
        preference_form = PreferenceLogementForm(request.POST)

        if candidature_form.is_valid() and preference_form.is_valid():
            # Les données sont valides.
            # L'enregistrement en base sera ajouté
            # après la validation des modèles par M1.
            message = "Les informations du formulaire sont valides."
        else:
            message = None

    else:
        candidature_form = CandidatureForm()
        preference_form = PreferenceLogementForm()
        message = None

    return render(
        request,
        'reservations/candidature.html',
        {
            'candidature_form': candidature_form,
            'preference_form': preference_form,
            'message': message,
        }
    )


def consulter_candidatures(request):

    # La récupération des candidatures depuis la base
    # sera ajoutée après la création des modèles par M1.

    candidatures = []

    return render(
        request,
        'reservations/mes_candidatures.html',
        {
            'candidatures': candidatures,
        }
    )

