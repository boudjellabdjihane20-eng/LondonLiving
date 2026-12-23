
from django.urls import path
from . import views

app_name = 'reservations'

urlpatterns = [
    path(
        'recherche/',
        views.recherche_chambres,
        name='recherche_chambres'
    ),
]
path(
    'candidature/',
    views.creer_candidature,
    name='creer_candidature'
),

path(
    'mes-candidatures/',
    views.consulter_candidatures,
    name='consulter_candidatures'
),