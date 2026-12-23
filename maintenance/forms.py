
from django import forms
from .models import DemandeMaintenance


class DemandeMaintenanceForm(forms.ModelForm):

    class Meta:
        model = DemandeMaintenance
        fields = [
            "categorie",
            "description",
            "photo",
            "urgence"
        ]

        widgets = {
            "categorie": forms.Select(attrs={
                "class": "form-select"
            }),
            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Décrivez le problème rencontré..."
            }),
            "photo": forms.ClearableFileInput(attrs={
                "class": "form-control"
            }),
            "urgence": forms.Select(attrs={
                "class": "form-select"
            }),
        }
