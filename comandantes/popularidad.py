"""Lo más jugado en torneos cEDH: recuento, puestos y tramos del filtro."""

from collections import Counter

from django.db import DatabaseError, transaction

from .models import Carta, Pareja, Popularidad

# clave: (primer puesto, último)
TRAMOS = {"muy": (1, 25), "bastante": (26, 100), "poco": (101, None)}
SIN_JUGAR = "nada"
VALORES = [*TRAMOS, SIN_JUGAR]


@transaction.atomic
def importar(torneos):
    """Cuenta los mazos de cada comandante o pareja y sustituye la clasificación."""
    sueltas, parejas = _conocidas()
    mazos = Counter()
    for torneo in torneos:
        if torneo.get("isTeamEvent"):
            continue
        for mazo in torneo.get("standings") or []:
            # «A / B» si son dos; de una carta de dos caras viene solo la primera.
            nombres = (mazo.get("leader") or "").split(" / ")
            clave = sueltas.get(nombres[0]) if len(nombres) == 1 else parejas.get(frozenset(nombres))
            if clave:
                mazos[clave] += 1
    if not mazos:
        raise ValueError("Ningún mazo reconocido: se conserva la clasificación anterior.")
    orden = sorted(mazos, key=lambda clave: (-mazos[clave], clave[0]))
    Popularidad.objects.all().delete()
    Popularidad.objects.bulk_create([
        Popularidad(puesto=n, primera_id=ids[0], segunda_id=ids[1] if len(ids) == 2 else None, mazos=mazos[nombre, ids])
        for n, (nombre, ids) in enumerate(orden, 1)
    ], batch_size=500)
    return len(orden)


def _cara(nombre):
    return nombre.split(" // ")[0]


def _conocidas():
    """{nombre: (nombre, ids)} de lo que se puede jugar; el nombre desempata."""
    sueltas = {}
    for pk, nombre in Carta.objects.filter(puede_solo=True, prohibida=False).values_list("pk", "nombre_en"):
        sueltas[nombre] = sueltas[_cara(nombre)] = (nombre, (pk,))
    parejas = {}
    for a, b, na, nb in Pareja.objects.values_list(
            "primera_id", "segunda_id", "primera__nombre_en", "segunda__nombre_en"):
        parejas[frozenset((_cara(na), _cara(nb)))] = (na, (a, b))
    return sueltas, parejas


def hay():
    try:
        return Popularidad.objects.exists()
    except DatabaseError:  # la web se publica antes de crear la tabla
        return False


def puestos():
    """{ids: puesto}, sin importar el orden dentro de una pareja."""
    try:
        filas = list(Popularidad.objects.values_list("primera_id", "segunda_id", "puesto"))
    except DatabaseError:
        return {}
    return {frozenset(i for i in (a, b) if i): puesto for a, b, puesto in filas}


def en_tramo(puesto, valores):
    if puesto is None:
        return SIN_JUGAR in valores
    for desde, hasta in (TRAMOS[v] for v in valores if v in TRAMOS):
        if puesto >= desde and (hasta is None or puesto <= hasta):
            return True
    return False
