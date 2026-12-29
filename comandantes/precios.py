"""Precio aproximado de cada comandante: el de su edición más barata en Cardmarket, según Scryfall.

Solo se enseña en la web, nunca en la API: Scryfall no deja reenviar sus datos.
"""

from datetime import date, timedelta
from decimal import Decimal

from django.db import DatabaseError, transaction
from django.utils import timezone
from django.utils.formats import date_format

from . import reglas
from .models import Carta, Importacion, Precio

# clave: (desde, hasta), sin incluir el segundo
TRAMOS = {"1": (0, 1), "5": (1, 5), "20": (5, 20), "50": (20, 50), "mas": (50, None)}
# Con datos más viejos es mejor no decir nada.
DIAS = 3


def _se_juega(carta):
    return not (carta.get("digital") or carta.get("oversized") or carta.get("border_color") == "gold"
                or carta.get("set_type") == "memorabilia")


@transaction.atomic
def importar(cartas):
    conocidas = dict(Carta.objects.values_list("oracle_id", "pk"))
    baratas = {}
    for carta in cartas:
        pk = conocidas.get(carta.get("oracle_id") or reglas.frontal(carta).get("oracle_id"))
        if not pk or not _se_juega(carta):
            continue
        suyos = carta.get("prices") or {}
        for euros in (suyos.get("eur"), suyos.get("eur_foil")):
            if euros and (pk not in baratas or Decimal(euros) < baratas[pk][0]):
                baratas[pk] = Decimal(euros), carta.get("cardmarket_id")
    if not baratas:
        raise ValueError("Ningún precio reconocido: se conservan los anteriores.")
    Precio.objects.all().delete()
    Precio.objects.bulk_create(
        [Precio(carta_id=pk, euros=euros, cardmarket=producto) for pk, (euros, producto) in baratas.items()], batch_size=500)
    return len(baratas)


def fecha():
    """El día de los precios, o None si no hay o son viejos."""
    try:
        guardada = Importacion.objects.filter(archivo="precios").values_list("fecha", flat=True).first()
    except DatabaseError:
        return None
    dia = date.fromisoformat(guardada[:10]) if guardada else None
    return dia if dia and dia >= timezone.localdate() - timedelta(days=DIAS) else None


def de(ids=None):
    """{carta: euros}"""
    try:
        filas = Precio.objects.all() if ids is None else Precio.objects.filter(carta__in=ids)
        return dict(filas.values_list("carta_id", "euros"))
    except DatabaseError:  # la web se publica antes de crear la tabla
        return {}


def suma(ids, euros):
    """Lo que cuestan juntas; None si falta el precio de alguna."""
    return sum(euros[i] for i in ids) if all(i in euros for i in ids) else None


def en_tramo(total, valores):
    if total is None:
        return False
    return any(desde <= total and (hasta is None or total < hasta) for desde, hasta in (TRAMOS[v] for v in valores))


def escrito(euros, lang):
    cifra = f"{euros:,.2f}"
    return f"≈ €{cifra}" if lang == "en" else f"≈ {cifra.translate(str.maketrans(',.', '.,'))} €"


def ficha(carta, lang):
    """Lo que se enseña junto a una carta, o None."""
    dia = fecha()
    try:
        precio = Precio.objects.filter(carta=carta).first() if dia else None
    except DatabaseError:
        return None
    if not precio:
        return None
    producto = f"https://www.cardmarket.com/{lang}/Magic/Products?idProduct={precio.cardmarket}" if precio.cardmarket else ""
    return {"texto": escrito(precio.euros, lang), "dia": date_format(dia, "j M Y").lower() if lang == "es" else date_format(dia, "j M Y"), "enlace": producto}
