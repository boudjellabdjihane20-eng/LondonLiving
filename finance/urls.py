from django.urls import path
from . import views
from django.views.generic import RedirectView

urlpatterns = [
    # Cette ligne nouvelle : quand on va sur /finance/, redirige vers /finance/accords/
    path('', RedirectView.as_view(pattern_name="liste_accords_m3")),
    path("accords/", views.liste_accords_m3, name="liste_accords_m3"),
    path("accords/<int:id_accord>/", views.detail_accord_m3, name="detail_accord_m3"),
    path("dashboard/", views.dashboard_m3, name="dashboard_m3"),
]
