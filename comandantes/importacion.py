"""Pasa las cartas de Scryfall a la base de datos. No borra cartas."""

from itertools import combinations

from django.db import transaction

from . import reglas
from .models import Carta, Pareja


def campos(carta):
    cara = reglas.frontal(carta)
    imagenes = carta.get("image_uris") or cara.get("image_uris") or {}
    tipo, detalle = reglas.tipo_pareja(carta)
    comandante = reglas.es_comandante(carta)
    return {
        "nombre_en": carta["name"],
        "tipo_en": carta.get("type_line") or cara.get("type_line", ""),
        "texto_en": reglas.texto(carta),
        "identidad": reglas.identidad(carta.get("color_identity", [])),
        "valor_mana": int(carta.get("cmc", cara.get("cmc", 0))),
        "fuerza": cara.get("power") or carta.get("power", ""),
        "resistencia": cara.get("toughness") or carta.get("toughness", ""),
        "rareza": carta.get("rarity", ""),
        "palabras_clave": carta.get("keywords", []),
        "game_changer": carta.get("game_changer", False),
        "prohibida": carta["legalities"]["commander"] == "banned",
        "edicion": carta.get("set", ""),
        "imagen": imagenes.get("normal", ""),
        "url_scryfall": carta.get("scryfall_uri", ""),
        "puede_solo": comandante,
        "es_trasfondo": reglas.es_trasfondo(carta),
        "es_doctor": reglas.es_doctor(carta),
        "tipo_pareja": tipo,
        "detalle_pareja": detalle,
    }


def interesa(carta):
    if reglas.es_comandante(carta):
        return True
    legal = carta.get("legalities", {}).get("commander") in ("legal", "banned")
    return legal and "paper" in carta.get("games", []) and reglas.es_trasfondo(carta)


@transaction.atomic
def importar_cartas(cartas):
    total = 0
    for carta in cartas:
        if interesa(carta):
            Carta.objects.update_or_create(oracle_id=carta["oracle_id"], defaults=campos(carta))
            total += 1
    return total


def _impreso(carta, campo):
    caras = carta.get("card_faces") or [carta]
    separador = "\n" if campo == "printed_text" else " // "
    return separador.join(c[campo] for c in caras if c.get(campo))


@transaction.atomic
def importar_espanol(cartas):
    conocidas = set(Carta.objects.values_list("oracle_id", flat=True))
    ultimas = {}
    for carta in cartas:
        if carta.get("lang") != "es":
            continue
        oracle_id = carta.get("oracle_id") or reglas.frontal(carta).get("oracle_id")
        if oracle_id not in conocidas or not _impreso(carta, "printed_name"):
            continue
        fecha = carta.get("released_at", "")
        if oracle_id not in ultimas or fecha > ultimas[oracle_id][0]:
            ultimas[oracle_id] = (
                fecha,
                {
                    "nombre_es": _impreso(carta, "printed_name"),
                    "tipo_es": _impreso(carta, "printed_type_line"),
                    "texto_es": _impreso(carta, "printed_text"),
                },
            )
    for oracle_id, (_, datos) in ultimas.items():
        Carta.objects.filter(oracle_id=oracle_id).update(**datos)
    return len(ultimas)


def _candidatas(cartas):
    """Parejas posibles según el tipo de cada carta."""
    por_nombre = {c.nombre_en: c for c in cartas}
    grupos = {}
    for c in cartas:
        if c.tipo_pareja in ("partner", "partner_grupo"):
            grupos.setdefault((c.tipo_pareja, c.detalle_pareja), []).append(c)
    for grupo in grupos.values():
        yield from combinations(grupo, 2)
    for c in cartas:
        if c.tipo_pareja == "partner_con" and (otra := por_nombre.get(c.detalle_pareja)):
            yield c, otra
        elif c.tipo_pareja == "trasfondo":
            yield from ((c, o) for o in cartas if o.es_trasfondo)
        elif c.tipo_pareja == "doctor":
            yield from ((c, o) for o in cartas if o.es_doctor)


@transaction.atomic
def calcular_parejas():
    Pareja.objects.all().delete()
    vistas = {}
    for a, b in _candidatas(list(Carta.objects.filter(prohibida=False))):
        clave = frozenset((a.pk, b.pk))
        if len(clave) == 2 and clave not in vistas:
            vistas[clave] = Pareja(primera=a, segunda=b, identidad=reglas.identidad(a.identidad + b.identidad))
    Pareja.objects.bulk_create(vistas.values())
    return len(vistas)
