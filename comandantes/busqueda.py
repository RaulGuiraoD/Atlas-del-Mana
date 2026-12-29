import random

from django.db.models import Q

from .filtros import GRUPOS, TRAMOS_MANA, subconjuntos
from .rasgos import CUALQUIERA
from .models import Carta, Pareja
from .orden import ordenar
from .variados import MUESTRA, variar

POR_PAGINA = 24


def _colores(filtros):
    colores = filtros["colores"]
    if colores is None:
        return Q()
    if filtros["exacto"] == "1":
        return Q(identidad=colores)
    return Q(identidad__in=subconjuntos(colores))


def _mana(tramos, prefijo=""):
    condicion = Q()
    for tramo in tramos or []:
        campo, valor = TRAMOS_MANA[tramo].children[0]
        condicion |= Q(**{prefijo + campo: valor})
    return condicion


def _opcionales(filtros, sueltas, parejas):
    """Cada filtro restringe; en una pareja basta con que una carta lo cumpla."""
    for grupo in ("estilo", *GRUPOS):
        if valores := filtros.get(grupo):
            if grupo == "raza":
                valores = [*valores, CUALQUIERA]
            ids = Carta.objects.filter(rasgos__grupo=grupo, rasgos__clave__in=valores).values("pk")
            sueltas = sueltas.filter(pk__in=ids)
            parejas = parejas.filter(Q(primera__in=ids) | Q(segunda__in=ids))
    if tipos := filtros.get("pareja"):
        sueltas = sueltas.none()
        parejas = parejas.filter(Q(primera__tipo_pareja__in=tipos) | Q(segunda__tipo_pareja__in=tipos))
    if valor := filtros.get("game_changer"):
        alguna = Q(primera__game_changer=True) | Q(segunda__game_changer=True)
        sueltas = sueltas.filter(game_changer=valor == "1")
        parejas = parejas.filter(alguna if valor == "1" else ~alguna)
    return sueltas, parejas


def buscar(filtros, al_azar=False, semilla=None):
    """Devuelve el total y las cartas de la página pedida, agrupadas. Al azar, una; con semilla, unas pocas variadas."""
    sueltas = Carta.objects.none()
    parejas = Pareja.objects.none()
    if filtros["cantidad"] in ("1", "any"):
        sueltas = Carta.objects.filter(
            _colores(filtros), _mana(filtros["mv"]), puede_solo=True, prohibida=False
        )
    if filtros["cantidad"] in ("2", "any"):
        # Basta con que una de las dos cumpla el valor de maná.
        mana = _mana(filtros["mv"], "primera__") | _mana(filtros["mv"], "segunda__")
        parejas = Pareja.objects.filter(_colores(filtros), mana)

    sueltas, parejas = _opcionales(filtros, sueltas, parejas)
    claves = ordenar(filtros, sueltas, parejas)
    inicio = (filtros["pagina"] - 1) * POR_PAGINA
    pagina = claves[inicio : inicio + POR_PAGINA]
    if al_azar:
        pagina = [random.choice(claves)] if claves else []
    elif semilla and len(claves) > MUESTRA:
        identidades = {(pk,): i for pk, i in sueltas.values_list("pk", "identidad")}
        identidades |= {(a, b): i for a, b, i in parejas.values_list("primera_id", "segunda_id", "identidad")}
        pagina = variar(identidades, semilla)
    cartas = Carta.objects.in_bulk({pk for ids in pagina for pk in ids})
    return len(claves), [[cartas[pk] for pk in ids] for ids in pagina]
