"""Buscar comandantes por su nombre, en español o en inglés, sin mirar acentos."""

import unicodedata
from difflib import get_close_matches

from .models import Carta


def sin_acentos(texto):
    plano = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in plano if not unicodedata.combining(c)).casefold()


def por_nombre(texto, limite):
    buscado = sin_acentos(texto.strip()[:60])
    if len(buscado) < 2:
        return []
    filas = Carta.objects.filter(prohibida=False).values_list("pk", "nombre_en", "nombre_es")
    halladas = [
        # Primero los que empiezan así.
        (not any(sin_acentos(n).startswith(buscado) for n in (en, es) if n), es or en, pk)
        for pk, en, es in filas
        if buscado in sin_acentos(en) or buscado in sin_acentos(es)
    ]
    claves = [pk for *_, pk in sorted(halladas)[:limite]]
    cartas = Carta.objects.in_bulk(claves)
    return [cartas[pk] for pk in claves]


def quiza(texto, limite=3):
    """Nombres que se escriben casi igual, para cuando no sale ninguno."""
    buscado = sin_acentos(texto.strip()[:60])
    if len(buscado) < 3:
        return []
    empiezan, contienen = {}, {}
    for en, es in Carta.objects.filter(prohibida=False).order_by("nombre_en").values_list("nombre_en", "nombre_es"):
        for nombre in filter(None, (en, es)):
            plano = sin_acentos(nombre)
            primera, *otras = plano.replace(",", "").split()
            for trozo in (plano, plano[:len(buscado)], primera):
                empiezan.setdefault(trozo, es or en)
            for trozo in otras:
                contienen.setdefault(trozo, es or en)
    opciones = contienen | empiezan  # si coinciden, gana quien empieza así
    cercanos = get_close_matches(buscado, opciones, n=limite * 3, cutoff=0.7)
    return list(dict.fromkeys(opciones[c] for c in cercanos))[:limite]
