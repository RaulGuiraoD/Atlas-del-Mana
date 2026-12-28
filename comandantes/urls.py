from django.urls import path

from . import views

urlpatterns = [
    path("comandantes", views.comandantes),
    path("filtros", views.filtros),
    path("nombres", views.nombres),
    path("parecidos", views.parecidos),
    path("artes", views.artes),
]
