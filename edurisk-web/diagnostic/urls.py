from django.urls import path

from . import views

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("priorites/", views.priorites, name="priorites"),
    path("modele/", views.modele, name="modele"),
    path("api/diagnostic", views.api_diagnostic, name="api_diagnostic"),
    path("api/sante", views.api_sante, name="api_sante"),
]
