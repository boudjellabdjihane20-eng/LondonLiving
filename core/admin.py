from django.contrib import admin
from .models import (
    Ville,
    TypeChambre,
    Residence,
    Batiment,
    Etage,
    Chambre,
    Tarif
)


admin.site.register(Ville)
admin.site.register(TypeChambre)
admin.site.register(Residence)
admin.site.register(Batiment)
admin.site.register(Etage)
admin.site.register(Chambre)
admin.site.register(Tarif)