"""Explica por qué sale cada resultado."""

from . import precios
from .colores import nombre_colores
from .estilos import ESTILOS
from .filtros import TRAMOS_MANA
from .idioma import traducir
from .models import Rasgo
from .orden import FILTROS_CON_RASGOS, cumplidos
from .popularidad import puestos
from .rasgos import CUALQUIERA

PAREJAS = {"partner": "Partner", "partner_con": "Partner", "partner_grupo": "Partner",
           "trasfondo": "Trasfondo", "doctor": "Acompañante del Doctor"}


def motivos(filtros, grupos):
    """Una lista de motivos por cada grupo de cartas."""
    lang = filtros["lang"]
    marcados = cumplidos(filtros)
    campo = "nombre_es" if lang == "es" else "nombre_en"
    nombres = {
        (r.grupo, r.clave): getattr(r, campo) or r.nombre_en
        for r in Rasgo.objects.filter(grupo__in=FILTROS_CON_RASGOS)
    } | {("estilo", clave): traducir(e.nombre, lang) for clave, e in ESTILOS.items()}
    orden = [(g, v) for g in FILTROS_CON_RASGOS for v in filtros.get(g) or []]
    puesto = puestos() if filtros.get("popularidad") else {}
    listas = [_de_grupo(filtros, cartas, marcados, nombres, orden, puesto) for cartas in grupos]
    if filtros.get("presupuesto"):
        euros = precios.de([c.pk for cartas in grupos for c in cartas])
        for motivos_, cartas in zip(listas, grupos):
            motivos_.append(precios.escrito(precios.suma([c.pk for c in cartas], euros), lang))
    return listas


def _de_grupo(filtros, cartas, marcados, nombres, orden, puesto):
    es = filtros["lang"] == "es"
    colores = "".join(c.identidad for c in cartas)
    lista = [nombre_colores(colores, filtros["lang"])]
    if tramos := filtros.get("mv"):
        for carta in cartas:
            if any(_en_tramo(carta.valor_mana, t) for t in tramos):
                lista.append(f"{'Valor de maná' if es else 'Mana value'} {carta.valor_mana}")
                break
    if len(cartas) == 2:
        tipo = next(c.tipo_pareja for c in cartas if c.tipo_pareja)
        lista.append(f"{'Pareja por' if es else 'Paired by'} {traducir(PAREJAS[tipo], filtros['lang'])}")
    juntos = set().union(*(marcados.get(c.pk, set()) for c in cartas))
    lista += [nombres[rasgo] for rasgo in orden if rasgo in juntos and rasgo in nombres]
    if filtros.get("raza") and ("raza", CUALQUIERA) in _todos(cartas):
        lista.append("Es de todas las razas" if es else "Every creature type")
    if filtros.get("game_changer") == "1":
        lista.append("Game Changer")
    if lugar := puesto.get(frozenset(c.pk for c in cartas)):
        lista.append(f"Puesto {lugar} en torneos" if es else f"Rank {lugar} in tournaments")
    return lista


def distintivos(listas):
    """Sin lo que cumplen todas las cartas a la vista: eso ya lo dicen los filtros."""
    if len(listas) < 2:
        return listas
    comunes = set.intersection(*map(set, listas))
    return [[m for m in lista if m not in comunes or m.startswith("≈")] for lista in listas]


def _en_tramo(valor, tramo):
    campo, limite = TRAMOS_MANA[tramo].children[0]
    if campo.endswith("lte"):
        return valor <= limite
    if campo.endswith("gte"):
        return valor >= limite
    return valor == limite


def _todos(cartas):
    return {
        (g, v) for c in cartas for g, v in c.rasgos.filter(grupo="raza").values_list("grupo", "clave")
    }


def afinidad(filtros, grupos):
    """Cuánto de lo marcado cumple cada resultado; None si solo hay un criterio."""
    marcados = cumplidos(filtros)
    pedidos = sum(len(filtros.get(g) or []) for g in FILTROS_CON_RASGOS)
    # Con «como mucho», acertar los colores también cuenta.
    colores = filtros["colores"] if filtros["exacto"] == "0" else None
    total = pedidos + (colores is not None)
    if total < 2:
        return [None] * len(grupos)
    resultado = []
    for cartas in grupos:
        hechos = len(set().union(*(marcados.get(c.pk, set()) for c in cartas)))
        if colores is not None:
            identidad = set("".join(c.identidad for c in cartas))
            hechos += identidad == set(colores)
        resultado.append({"hechos": hechos, "total": total, "marcas": [i < hechos for i in range(total)]})
    return resultado
