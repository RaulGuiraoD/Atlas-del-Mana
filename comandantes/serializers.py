from rest_framework import serializers

from . import cartas_es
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
        """En la API, el español es solo el impreso."""
        if self.context["lang"] == "es" and carta.nombre_es:
            return getattr(carta, f"{campo}_es")
        return getattr(carta, f"{campo}_en")

    def _en_espanol(self):
        return self.context.get("web") and self.context["lang"] == "es"

    def get_nombre(self, carta):
        # En la web, el mismo que se lee en la imagen.
        return carta.nombre_en if self.context.get("web") else self._idioma(carta, "nombre")

    def get_tipo(self, carta):
        return cartas_es.tipo(carta) if self._en_espanol() else self._idioma(carta, "tipo")

    def get_texto(self, carta):
        return cartas_es.texto(carta) if self._en_espanol() else self._idioma(carta, "texto")

    def get_pagina(self, carta):
        return pagina(carta.nombre_en)

    def get_artes(self, carta):
        return self.context.get("artes", {}).get(carta.pk, [])

    def get_sin_espanol(self, carta):
        return not carta.nombre_es
