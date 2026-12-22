from django.urls import path
from . import views

urlpatterns = [
    path("accords/", views.liste_accords_m3, name="liste_accords_m3"),
    path("accords/<int:id_accord>/", views.detail_accord_m3, name="detail_accord_m3"),
    path("dashboard/", views.dashboard_m3, name="dashboard_m3"),
]
