from django.contrib import admin
from .models import (Chambre, Etudiant, AccordOccupation, Echeance, Facture,
                     Paiement, Recu, DepotGarantie, EtatDesLieux,
    LigneEtatDesLieux)

admin.site.register(Chambre)
admin.site.register(Etudiant)
admin.site.register(AccordOccupation)
admin.site.register(Echeance)
admin.site.register(Facture)
admin.site.register(Paiement)
admin.site.register(Recu)
admin.site.register(DepotGarantie)
admin.site.register(EtatDesLieux)
admin.site.register(LigneEtatDesLieux)

# Register your models here.
