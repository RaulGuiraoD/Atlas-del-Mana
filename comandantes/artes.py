"""Artes de cada carta, para verlos con las flechas."""

from django.db import DatabaseError

from .models import Arte


def de(cartas):
    """{pk: [artes]}, solo de las que tienen más de uno; primero el de siempre."""
    por_carta = {}
    try:
        for a in Arte.objects.filter(carta__in=[c.pk for c in cartas]):
            por_carta.setdefault(a.carta_id, []).append({
                "id": a.ilustracion, "imagen": a.imagen, "dorso": a.imagen_dorso,
                "coleccion": a.coleccion, "anio": a.fecha[:4],
            })
    except DatabaseError:
        # Al publicar, la web llega unos minutos antes que la migración.
        return {}
    return {pk: artes for pk, artes in por_carta.items() if len(artes) > 1}


def contexto(lang, cartas, web=False):
    """Lo que necesita CartaSerializer para incluirlos sin consultar carta a carta."""
    return {"lang": lang, "web": web, "artes": de(cartas)}
