from rest_framework import serializers

from .enlaces import pagina
from .models import Carta


class CartaSerializer(serializers.ModelSerializer):
    nombre = serializers.SerializerMethodField()
    tipo = serializers.SerializerMethodField()
    texto = serializers.SerializerMethodField()
    artes = serializers.SerializerMethodField()
    sin_espanol = serializers.SerializerMethodField()
    pagina = serializers.SerializerMethodField()

    class Meta:
        model = Carta
        fields = [
            "oracle_id", "nombre", "nombre_en", "nombre_es", "tipo", "texto",
            "sin_espanol", "identidad", "valor_mana", "imagen", "imagen_dorso", "url_scryfall", "pagina", "artes",
        ]

    def _idioma(self, carta, campo):
        if self.context["lang"] == "es" and carta.nombre_es:
            return getattr(carta, f"{campo}_es")
        return getattr(carta, f"{campo}_en")

    def get_nombre(self, carta):
        return self._idioma(carta, "nombre")

    def get_tipo(self, carta):
        return self._idioma(carta, "tipo")

    def get_texto(self, carta):
        return self._idioma(carta, "texto")

    def get_pagina(self, carta):
        return pagina(carta.nombre_en)

    def get_artes(self, carta):
        return self.context.get("artes", {}).get(carta.pk, [])

    def get_sin_espanol(self, carta):
        return not carta.nombre_es
