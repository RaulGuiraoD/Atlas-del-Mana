"""Valida los parámetros contra listas cerradas."""

from django.db.models import Q
from rest_framework import serializers

from .reglas import ORDEN_COLORES, identidad

TRAMOS_MANA = {
    "1-2": Q(valor_mana__lte=2),
    "3": Q(valor_mana=3),
    "4": Q(valor_mana=4),
    "5": Q(valor_mana=5),
    "6+": Q(valor_mana__gte=6),
}


class Filtros(serializers.Serializer):
    colores = serializers.RegexField(r"^(any|C|[WUBRG]{1,5})$")
    mv = serializers.CharField(max_length=20)
    cantidad = serializers.ChoiceField(["1", "2", "any"])
    exacto = serializers.ChoiceField(["1", "0"], default="1")
    lang = serializers.ChoiceField(["es", "en"], default="es")
    pagina = serializers.IntegerField(min_value=1, max_value=1000, default=1)

    def validate_colores(self, valor):
        if valor == "any":
            return None
        return identidad(valor)

    def validate_mv(self, valor):
        if valor == "any":
            return None
        tramos = valor.split(",")
        if not set(tramos) <= set(TRAMOS_MANA):
            raise serializers.ValidationError(f"Valores admitidos: {', '.join(TRAMOS_MANA)} o any")
        return tramos


def subconjuntos(colores):
    resultado = [""]
    for color in ORDEN_COLORES:
        if color in colores:
            resultado += [previo + color for previo in resultado]
    return resultado
