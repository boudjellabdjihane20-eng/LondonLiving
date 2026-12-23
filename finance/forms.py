from django import forms

from .models import Paiement
from .service import solde_restant

class PaiementForm(forms.ModelForm):
    class Meta:
        model = Paiement
        fields = ["date", "montant", "moyen", "reference", "statut"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "montant": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
            "moyen": forms.TextInput(attrs={"placeholder": "Virement, espèces, carte..."}),
            "reference": forms.TextInput(attrs={"placeholder": "Référence bancaire (optionnel)"}),
        }

    def __init__(self, *args, facture=None, **kwargs):
        self.facture = facture
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "champ"

    def clean_montant(self):
        montant = self.cleaned_data.get("montant")
        if montant is None or montant <= 0:
            raise forms.ValidationError("Le montant doit être supérieur à 0.")
        if self.facture is not None:
            restant = solde_restant(self.facture)
            if montant > restant:
                raise forms.ValidationError(
                    f"Le montant dépasse le solde restant ({restant} £)."
                )
        return montant