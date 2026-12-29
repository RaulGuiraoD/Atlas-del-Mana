"""Valida los parámetros contra listas cerradas."""

from django.db.models import Q
from rest_framework import serializers

from .estilos import ESTILOS
from .models import Rasgo
from .popularidad import VALORES as POPULARIDAD
from .precios import TRAMOS as PRESUPUESTO
from .rasgos import CUALQUIERA, DE_CARTA, DE_IMPRESIONES
from .reglas import ORDEN_COLORES, identidad

GRUPOS = DE_CARTA + DE_IMPRESIONES
TIPOS_PAREJA = ["partner", "partner_con", "partner_grupo", "trasfondo", "doctor"]

TRAMOS_MANA = {
    "1-2": Q(valor_mana__lte=2),
    "3": Q(valor_mana=3),
    "4": Q(valor_mana=4),
    "5": Q(valor_mana=5),
    "6+": Q(valor_mana__gte=6),
}


def _lista(valor, admitidos, campo=None):
    valores = valor.split(",")
    if not set(valores) <= set(admitidos):
        error = "Valor no admitido"
        raise serializers.ValidationError({campo: error} if campo else error)
    return valores


class Filtros(serializers.Serializer):
    colores = serializers.RegexField(r"^(any|C|[WUBRG]{1,5})$")
    mv = serializers.CharField(max_length=20)
    cantidad = serializers.ChoiceField(["1", "2", "any"])
    exacto = serializers.ChoiceField(["1", "0"], default="1")
    lang = serializers.ChoiceField(["es", "en"], default="es")
    pagina = serializers.IntegerField(min_value=1, max_value=1000, default=1)
    estilo = serializers.CharField(max_length=300)
    pareja = serializers.CharField(max_length=100, required=False)
    game_changer = serializers.ChoiceField(["1", "0"], required=False)
    popularidad = serializers.CharField(max_length=60, required=False)
    presupuesto = serializers.CharField(max_length=30, required=False)

    def get_fields(self):
        campos = super().get_fields()
        for grupo in GRUPOS:
            campos[grupo] = serializers.CharField(max_length=300, required=False)
        return campos

    def validate_estilo(self, valor):
        if valor == "any":
            return None
        return _lista(valor, ESTILOS)

    def validate_pareja(self, valor):
        return _lista(valor, TIPOS_PAREJA)

    def validate_popularidad(self, valor):
        return _lista(valor, POPULARIDAD)

    def validate_presupuesto(self, valor):
        return _lista(valor, PRESUPUESTO)

    def validate(self, datos):
        for grupo in GRUPOS:
            if grupo in datos:
                conocidas = Rasgo.objects.filter(grupo=grupo).exclude(clave=CUALQUIERA)
                datos[grupo] = _lista(datos[grupo], set(conocidas.values_list("clave", flat=True)), grupo)
        return datos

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
