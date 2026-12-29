"""La página de un comandante: cómo se juega, cuánto se juega y qué tiene de raro."""

from urllib.parse import urlencode

from django.core.cache import cache
from django.db import DatabaseError

from .curiosidades import del_color, grupo_de_color
from .enlaces import pagina
from .estilos import ESTILOS
from .explicaciones import a_mano, explicar, principal
from .models import Carta, Popularidad
from .parecidos import indice

MAS_JUGADOS = 100


def _direcciones():
    return {pagina(nombre): pk for pk, nombre in Carta.objects.order_by("-nombre_en").values_list("pk", "nombre_en")}


def direcciones():
    return cache.get_or_set("comandantes", _direcciones, 60 * 60)


def por_direccion(trozo):
    pk = direcciones().get(f"/comandante/{trozo}")
    return Carta.objects.prefetch_related("rasgos").filter(pk=pk).first() if pk else None


def estilos(carta, votados=()):
    """Los suyos, con su porqué. Primero lo que dicen los votos, luego el principal comprobado a mano."""
    claves = [r.clave for r in carta.rasgos.all() if r.grupo == "estilo" and r.clave in ESTILOS]
    de_siempre, escritos = principal(carta), list(a_mano().get(carta.nombre_en, {}))
    lugar = {c: n for n, c in enumerate(votados)}
    claves.sort(key=lambda c: (lugar.get(c, 99), c != de_siempre, escritos.index(c) if c in escritos else 99, ESTILOS[c].nombre))
    candidatas, rasgos, _ = indice()
    grupo = grupo_de_color(carta, candidatas)
    return [{
        "clave": c, "nombre": ESTILOS[c].nombre, "porque": explicar(carta, c), "principal": c == de_siempre,
        "iguales": sum(("estilo", c) in rasgos.get(pk, ()) for pk in grupo), "grupo": len(grupo),
        "glosario": "/glosario?" + urlencode({"tipo": "estilo", "q": ESTILOS[c].nombre}),
    } for c in claves]


def popularidad(carta):
    """Lo que se sabe de los torneos, en frases. Vacío si no ha salido en ninguno."""
    try:
        filas = list(Popularidad.objects.select_related("primera", "segunda").filter(primera__isnull=False))
    except DatabaseError:
        return []
    solos = [f for f in filas if not f.segunda]
    frases = []
    suya = next((f for f in solos if f.primera_id == carta.pk), None)
    if suya:
        frases.append(f"Es el nº {suya.puesto} en torneos cEDH, con {suya.mazos} mazo{'s' * (suya.mazos > 1)} en los últimos seis meses.")
        frases += _entre_los_suyos(carta, suya, solos) + _frente_a_los_mejores(carta, suya, solos)
    parejas = [f for f in filas if f.segunda and carta.pk in (f.primera_id, f.segunda_id)]
    if parejas:
        mejor = parejas[0]
        otra = mejor.segunda if mejor.primera_id == carta.pk else mejor.primera
        frases.append(f"Donde más se ve es junto a {otra.nombre_es or otra.nombre_en}: nº {mejor.puesto}, con {mejor.mazos} mazo{'s' * (mejor.mazos > 1)}.")
    return frases


def _entre_los_suyos(carta, suya, solos):
    por_delante = [f.primera for f in solos if f.primera.identidad == carta.identidad and f.puesto < suya.puesto]
    grupo = del_color(carta.identidad)
    if not por_delante:
        return [f"Es el más jugado de los {grupo}."]
    if len(por_delante) <= 2:
        return [f"De los {grupo}, solo tiene por delante a {' y '.join(c.nombre_es or c.nombre_en for c in por_delante)}."]
    return [f"Es el {len(por_delante) + 1}.º más jugado de los {grupo}."]


def _frente_a_los_mejores(carta, suya, solos):
    """Hechos que ayudan a entender el puesto, sin inventar el motivo."""
    mejores = [f.primera for f in solos[:MAS_JUGADOS]]
    if len(mejores) < MAS_JUGADOS:
        return []
    media = sum(c.valor_mana for c in mejores) / len(mejores)
    con_combo = set(Carta.objects.filter(pk__in=[c.pk for c in mejores], rasgos__grupo="estilo", rasgos__clave="combo").values_list("pk", flat=True))
    tiene = any((r.grupo, r.clave) == ("estilo", "combo") for r in carta.rasgos.all())
    coste = "menos que" if carta.valor_mana < media - .5 else "más que" if carta.valor_mana > media + .5 else "más o menos como"
    return [f"Cuesta {carta.valor_mana}, {coste} la media de los {MAS_JUGADOS} más jugados ({str(round(media, 1)).replace('.', ',')}). "
            f"Entre ellos, {len(con_combo)} encajan en Combo, y este {'también' if tiene else 'no'}."]
