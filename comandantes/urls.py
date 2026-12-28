from django.urls import path

from . import views

urlpatterns = [path("comandantes", views.comandantes)]
