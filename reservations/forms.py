
from django import forms
from django.utils import timezone

class RechercheChambreForm(forms.Form):

    ville = forms.CharField(
        label="Ville",
        required=False,
        max_length=100
    )

    type_logement = forms.CharField(
        label="Type de logement",
        required=False,
        max_length=100
    )

    budget_max = forms.DecimalField(
        label="Budget maximum",
        required=False,
        min_value=0
    )

    date_arrivee = forms.DateField(
        label="Date d'arrivée",
        required=True,
        widget=forms.DateInput(attrs={'type': 'date'})
    )

    date_depart = forms.DateField(
        label="Date de départ",
        required=True,
        widget=forms.DateInput(attrs={'type': 'date'})
    )

    def clean(self):
        cleaned_data = super().clean()

        date_arrivee = cleaned_data.get('date_arrivee')
        date_depart = cleaned_data.get('date_depart')

        if date_arrivee and date_depart:
            if date_depart <= date_arrivee:
                raise forms.ValidationError(
                    "La date de départ doit être postérieure à la date d'arrivée."
                )

        return cleaned_data
    def clean_date_arrivee(self):
        date_arrivee = self.cleaned_data.get('date_arrivee')

        if date_arrivee and date_arrivee < timezone.localdate():
           raise forms.ValidationError(
               "La date d'arrivée ne peut pas être dans le passé."
           )
  
        return date_arrivee
# ==========================================
# FORMULAIRES DE CANDIDATURE - MODULE M2
# ==========================================

from django import forms


class CandidatureForm(forms.Form):

    type_logement = forms.CharField(
        label="Type de logement souhaité",
        max_length=100
    )

    observations = forms.CharField(
        label="Observations complémentaires",
        required=False,
        widget=forms.Textarea(attrs={'rows': 3})
    )


class PreferenceLogementForm(forms.Form):

    borough = forms.CharField(
        label="Quartier souhaité",
        required=False,
        max_length=100
    )

    budget_max = forms.DecimalField(
        label="Budget maximum",
        required=False,
        min_value=0
    )


class DocumentJustificatifForm(forms.Form):

    type_document = forms.CharField(
        label="Type de document",
        max_length=100
    )

    fichier = forms.FileField(
        label="Joindre un document"
    )

    def clean_fichier(self):
        fichier = self.cleaned_data.get('fichier')

        if fichier:
            extensions = ['.pdf', '.jpg', '.jpeg', '.png']
            extension = fichier.name.lower().rsplit('.', 1)

            if len(extension) < 2 or '.' + extension[-1] not in extensions:
                raise forms.ValidationError(
                    "Formats autorisés : PDF, JPG, JPEG et PNG."
                )

            if fichier.size > 5 * 1024 * 1024:
                raise forms.ValidationError(
                    "Le fichier ne doit pas dépasser 5 Mo."
                )

            signature = fichier.read(8)
            fichier.seek(0)

            signatures = {
                '.pdf': signature.startswith(b'%PDF-'),
                '.jpg': signature.startswith(b'\xff\xd8\xff'),
                '.jpeg': signature.startswith(b'\xff\xd8\xff'),
                '.png': signature.startswith(b'\x89PNG\r\n\x1a\n'),
            }

            if not signatures['.' + extension[-1]]:
                raise forms.ValidationError(
                    "Le contenu du fichier ne correspond pas à son extension."
                )

        return fichier

class GarantForm(forms.Form):

    nom = forms.CharField(
        label="Nom du garant",
        max_length=100
    )

    prenom = forms.CharField(
        label="Prénom du garant",
        max_length=100
    )

    telephone = forms.CharField(
        label="Téléphone",
        max_length=20
    )

    email = forms.EmailField(
        label="Adresse e-mail",
        required=False
    )

    adresse = forms.CharField(
        label="Adresse du garant",
        widget=forms.Textarea(attrs={'rows': 2})
    )
