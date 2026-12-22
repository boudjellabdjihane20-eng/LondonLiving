
from django import forms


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
