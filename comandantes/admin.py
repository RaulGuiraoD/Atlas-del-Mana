from django.contrib import admin

from .models import Carta


@admin.register(Carta)
class CartaAdmin(admin.ModelAdmin):
    list_display = ["nombre_en", "nombre_es", "identidad", "valor_mana", "pendiente_revision"]
    list_filter = ["pendiente_revision", "prohibida"]
    search_fields = ["nombre_en", "nombre_es"]
