from django.db.models import Q

from .filtros import TRAMOS_MANA, subconjuntos
from .models import Carta, Pareja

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


def buscar(filtros):
    """Devuelve el total y las cartas de la página pedida, agrupadas."""
    sueltas = Carta.objects.none()
    parejas = Pareja.objects.none()
    if filtros["cantidad"] in ("1", "any"):
        sueltas = Carta.objects.filter(
            _colores(filtros), _mana(filtros["mv"]), puede_solo=True, prohibida=False
        )
    if filtros["cantidad"] in ("2", "any"):
        # Basta con que una de las dos cumpla el valor de maná.
        mana = _mana(filtros["mv"], "primera__") | _mana(filtros["mv"], "segunda__")
        parejas = Pareja.objects.filter(_colores(filtros), mana).select_related("primera", "segunda")

    total_sueltas = sueltas.count()
    total = total_sueltas + parejas.count()
    inicio = (filtros["pagina"] - 1) * POR_PAGINA
    fin = inicio + POR_PAGINA
    grupos = [[c] for c in sueltas[inicio:fin]]
    grupos += [
        [p.primera, p.segunda]
        for p in parejas[max(inicio - total_sueltas, 0) : max(fin - total_sueltas, 0)]
    ]
    return total, grupos
