"""Comandantes parecidos a otro, por los rasgos que comparten."""

import re
from collections import Counter
from math import log

from django.core.cache import cache
from django.db.models import Q

from .estilos import ESTILOS
from .idioma import traducir
from .models import Carta, Pareja, Rasgo

PESOS = {"estilo": 3, "mecanica": 2, "habilidad": 1}
RAZA_TRIBAL, RAZA = 2, 0.5
FUERA_DE_COLOR = 0.7
IDENTIFICADOR = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")


class NoValida(ValueError):
    pass


def leer(texto):
    """De «id» o «id,id» a sus cartas; None si no existen o no son pareja."""
    claves = texto.split(",")
    if len(claves) > 2 or len(set(claves)) < len(claves) or not all(IDENTIFICADOR.fullmatch(c) for c in claves):
        raise NoValida
    cartas = list(Carta.objects.filter(oracle_id__in=claves).order_by("nombre_en"))
    if len(cartas) < len(claves):
        return None
    if len(cartas) == 2:
        a, b = cartas
        if not Pareja.objects.filter(Q(primera=a, segunda=b) | Q(primera=b, segunda=a)).exists():
            return None
    return cartas


def _indice():
    """Candidatas, rasgos de cada carta y cuántas candidatas tienen cada rasgo."""
    candidatas = {
        pk: (nombre, set(identidad)) for pk, nombre, identidad
        in Carta.objects.filter(puede_solo=True, prohibida=False).values_list("pk", "nombre_en", "identidad")
    }
    rasgos = {}
    enlaces = Carta.rasgos.through.objects.filter(rasgo__grupo__in=(*PESOS, "raza"))
    for carta, grupo, clave in enlaces.values_list("carta_id", "rasgo__grupo", "rasgo__clave"):
        rasgos.setdefault(carta, set()).add((grupo, clave))
    cuentas = Counter(r for pk in candidatas for r in rasgos.get(pk, ()))
    return candidatas, rasgos, cuentas


def indice():
    return cache.get_or_set("parecidos", _indice, 60 * 60)


def parecidos(cartas, lang, limite):
    """Los más parecidos a una carta o pareja: [(carta, [en qué coincide])]."""
    candidatas, rasgos, cuentas = indice()
    propias = {c.pk for c in cartas}
    suyos = set().union(*(rasgos.get(pk, set()) for pk in propias))
    colores = set("".join(c.identidad for c in cartas))
    pesos = PESOS | {"raza": RAZA_TRIBAL if ("estilo", "tribal") in suyos else RAZA}

    def peso(rasgo):
        # Lo raro dice más que lo común.
        return pesos[rasgo[0]] * log(len(candidatas) / max(cuentas[rasgo], 1)) if candidatas else 0

    def suma(conjunto):
        return sum(map(peso, conjunto))

    hallados = []
    for pk, (nombre, identidad) in candidatas.items():
        otros = rasgos.get(pk, set())
        comunes = suyos & otros
        if pk in propias or not (junto := suma(comunes)):
            continue
        parecido = junto / suma(suyos | otros) * (1 if identidad <= colores else FUERA_DE_COLOR)
        hallados.append((-parecido, nombre, pk, comunes))
    hallados = sorted(hallados)[:limite]

    por_pk = Carta.objects.in_bulk([pk for *_, pk, _ in hallados])
    nombres = _nombres({r for *_, comunes in hallados for r in comunes}, lang)
    return [
        (por_pk[pk], list(dict.fromkeys(
            # El estilo y la mecánica de los contadores son lo mismo.
            nombres.get(("estilo", r[1]), nombres[r]) for r in sorted(comunes, key=lambda r: (-peso(r), r)) if peso(r) > 0
        ))[:3])
        for *_, pk, comunes in hallados
    ]


def _nombres(claves, lang):
    campo = "nombre_en" if lang == "en" else "nombre_es"
    hallados = Rasgo.objects.filter(grupo__in={g for g, _ in claves}, clave__in={c for _, c in claves})
    nombres = {(r.grupo, r.clave): getattr(r, campo) or r.nombre_en for r in hallados}
    return nombres | {(g, c): traducir(ESTILOS[c].nombre, lang) for g, c in claves if g == "estilo" and c in ESTILOS}
