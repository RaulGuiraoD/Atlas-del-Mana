"""Buscar comandantes por su nombre, en español o en inglés, sin mirar acentos."""

import unicodedata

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
