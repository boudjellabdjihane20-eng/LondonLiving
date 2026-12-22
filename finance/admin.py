from django.contrib import admin
from .models import (Chambre, Etudiant, AccordOccupation, Echeance, Facture,
                     Paiement, Recu, DepotGarantie)

admin.site.register(Chambre)
admin.site.register(Etudiant)
admin.site.register(AccordOccupation)
admin.site.register(Echeance)
admin.site.register(Facture)
admin.site.register(Paiement)
admin.site.register(Recu)
admin.site.register(DepotGarantie)

# Register your models here.
