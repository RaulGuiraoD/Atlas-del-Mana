"""La página de un comandante: cómo se juega, cuánto se juega y qué tiene de raro."""

from urllib.parse import urlencode

from django.core.cache import cache
from django.db import DatabaseError

from .curiosidades import del_color, grupo_de_color
from .enlaces import pagina
from .estilos import ESTILOS
from .explicaciones import a_mano, explicar, principal
from .idioma import actual, lista, raiz, t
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
    claves.sort(key=lambda c: (lugar.get(c, 99), c != de_siempre, escritos.index(c) if c in escritos else 99, ESTILOS[c].titulo))
    candidatas, rasgos, _ = indice()
    grupo = grupo_de_color(carta, candidatas)
    return [{
        "clave": c, "nombre": ESTILOS[c].titulo, "porque": explicar(carta, c), "principal": c == de_siempre,
        "iguales": sum(("estilo", c) in rasgos.get(pk, ()) for pk in grupo), "grupo": len(grupo),
        "glosario": f"{raiz()}/glosario?" + urlencode({"tipo": "estilo", "q": ESTILOS[c].titulo}),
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
        frases.append(t("Es el nº {puesto} en torneos cEDH, con {mazos} en los últimos seis meses.", puesto=suya.puesto, mazos=_mazos(suya)))
        frases += _entre_los_suyos(carta, suya, solos) + _frente_a_los_mejores(carta, suya, solos)
    parejas = [f for f in filas if f.segunda and carta.pk in (f.primera_id, f.segunda_id)]
    if parejas:
        mejor = parejas[0]
        otra = mejor.segunda if mejor.primera_id == carta.pk else mejor.primera
        frases.append(t("Donde más se ve es junto a {otra}: nº {puesto}, con {mazos}.", otra=otra.nombre_en, puesto=mejor.puesto, mazos=_mazos(mejor)))
    return frases


def _mazos(fila):
    return t("{n} mazo" if fila.mazos == 1 else "{n} mazos", n=fila.mazos)


def _entre_los_suyos(carta, suya, solos):
    por_delante = [f.primera for f in solos if f.primera.identidad == carta.identidad and f.puesto < suya.puesto]
    grupo = del_color(carta.identidad)
    if not por_delante:
        return [t("Es el más jugado de los {grupo}.", grupo=grupo)]
    if len(por_delante) <= 2:
        return [t("De los {grupo}, solo tiene por delante a {otros}.", grupo=grupo, otros=lista([c.nombre_en for c in por_delante]))]
    return [t("Es el {n}.º más jugado de los {grupo}.", n=len(por_delante) + 1, grupo=grupo)]


def _frente_a_los_mejores(carta, suya, solos):
    """Hechos que ayudan a entender el puesto, sin inventar el motivo."""
    mejores = [f.primera for f in solos[:MAS_JUGADOS]]
    if len(mejores) < MAS_JUGADOS:
        return []
    media = sum(c.valor_mana for c in mejores) / len(mejores)
    con_combo = set(Carta.objects.filter(pk__in=[c.pk for c in mejores], rasgos__grupo="estilo", rasgos__clave="combo").values_list("pk", flat=True))
    tiene = any((r.grupo, r.clave) == ("estilo", "combo") for r in carta.rasgos.all())
    coste = "menos que" if carta.valor_mana < media - .5 else "más que" if carta.valor_mana > media + .5 else "más o menos como"
    media = str(round(media, 1))
    return [" ".join((
        t("Cuesta {mana}, {coste} la media de los {n} más jugados ({media}).", mana=carta.valor_mana, coste=t(coste),
          n=MAS_JUGADOS, media=media if actual() == "en" else media.replace(".", ",")),
        t("Entre ellos, {n} encajan en Combo, y este también." if tiene else "Entre ellos, {n} encajan en Combo, y este no.", n=len(con_combo)),
    ))]
