"""Pasa las cartas de Scryfall a la base de datos. No borra cartas."""

import re
from collections import Counter
from itertools import combinations

from django.db import transaction

from . import estilos, rasgos, reglas
from .models import Arte, Carta, Pareja, Rasgo


def campos(carta):
    cara = reglas.frontal(carta)
    imagenes = carta.get("image_uris") or cara.get("image_uris") or {}
    caras = carta.get("card_faces") or []
    dorso = ""
    if len(caras) > 1 and not carta.get("image_uris"):
        dorso = (caras[1].get("image_uris") or {}).get("normal", "")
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
        "imagen_dorso": dorso,
        "puede_solo": comandante,
        "es_trasfondo": reglas.es_trasfondo(carta),
        "es_doctor": reglas.es_doctor(carta),
        "tipo_pareja": tipo,
        "detalle_pareja": detalle,
    }


def ilustraciones(carta):
    """Los artes que trae una impresión."""
    caras = carta.get("card_faces") or [carta]
    datos = {"coleccion": carta.get("set_name", ""), "fecha": carta.get("released_at", "")}
    # Una reversible es la misma carta por los dos lados.
    if carta.get("layout") != "reversible_card":
        caras = caras[:1]
        datos["imagen_dorso"] = campos(carta)["imagen_dorso"]
    for cara in caras:
        ilustracion = cara.get("illustration_id") or carta.get("illustration_id")
        imagen = (carta.get("image_uris") or cara.get("image_uris") or {}).get("normal")
        if ilustracion and imagen:
            yield {"ilustracion": ilustracion, "imagen": imagen, **datos}


def interesa(carta):
    if reglas.es_comandante(carta):
        return True
    legal = carta.get("legalities", {}).get("commander") in ("legal", "banned")
    return legal and reglas.es_trasfondo(carta)


@transaction.atomic
def importar_cartas(cartas, catalogos=None):
    nuevas, rasgos_de, artes, descartadas = {}, {}, {}, set()
    for carta in cartas:
        if not interesa(carta):
            descartadas.add(carta.get("oracle_id"))
        else:
            oracle_id = carta["oracle_id"]
            nuevas[oracle_id] = campos(carta)
            rasgos_de[oracle_id] = rasgos.de_carta(carta, catalogos)
            artes[oracle_id] = next(ilustraciones(carta), None)
    # En bloque: la base de datos está lejos y carta a carta tarda horas.
    if nuevas:
        Carta.objects.bulk_create(
            [Carta(oracle_id=o, **datos) for o, datos in nuevas.items()],
            update_conflicts=True,
            unique_fields=["oracle_id"],
            update_fields=list(next(iter(nuevas.values()))),
            batch_size=500,
        )
    ids = dict(Carta.objects.values_list("oracle_id", "pk"))
    propios = {ids[o]: r for o, r in rasgos_de.items()}
    _asignar(propios, rasgos.DE_CARTA)
    Arte.objects.filter(carta__in=list(propios), principal=True).delete()
    Arte.objects.bulk_create(
        [Arte(carta_id=ids[o], principal=True, **a) for o, a in artes.items() if a],
        update_conflicts=True,
        unique_fields=["carta", "ilustracion"],
        update_fields=["principal", "imagen", "imagen_dorso", "coleccion", "fecha"],
        batch_size=500,
    )
    # Las que ya no cumplen las reglas dejan de salir, sin borrarlas.
    antiguas = set(Carta.objects.values_list("oracle_id", flat=True)) & descartadas
    Carta.objects.filter(oracle_id__in=antiguas).update(puede_solo=False)
    return len(propios)


@transaction.atomic
def importar_estilos(etiquetas, correcciones, de_combo=None):
    """`de_combo`: los oracle_id de combo; None si no se han podido leer, y se dejan los que había."""
    if de_combo is None:
        de_combo = set(Carta.objects.filter(rasgos__grupo="estilo", rasgos__clave="combo").values_list("oracle_id", flat=True))
    marcadas = estilos.por_etiquetas(etiquetas)
    propios, ids = {}, {}
    campos_ = ("pk", "oracle_id", "nombre_en", "texto_en", "fuerza", "palabras_clave")
    for pk, oracle_id, nombre, texto, fuerza, palabras in Carta.objects.values_list(*campos_):
        ids[nombre] = pk
        leidos, etiquetados = estilos.por_texto(texto, nombre), marcadas.get(oracle_id, set())
        etiquetados = {e for e in etiquetados if estilos.etiqueta_vale(e, texto)}
        # Tagger cuenta el «ward» como impuesto, pero eso no es jugar stax.
        if "Ward" in palabras:
            etiquetados = etiquetados - {"stax"}
        propios[pk] = leidos | etiquetados | ({"combo"} if oracle_id in de_combo else set())
        propios[pk] = propios[pk] or estilos.por_defecto(texto, fuerza)
    for nombre, cambios in correcciones.items():
        anadir, quitar = set(cambios.get("añadir", [])), set(cambios.get("quitar", []))
        if nombre not in ids or (anadir | quitar) - set(estilos.ESTILOS):
            raise ValueError(f"Corrección no válida: {nombre}")
        propios[ids[nombre]] = (propios[ids[nombre]] | anadir) - quitar
    _asignar({pk: {("estilo", e) for e in claves} for pk, claves in propios.items()}, ["estilo"])
    return sum(bool(claves) for claves in propios.values())


def _asignar(por_carta, grupos, nombres=None):
    """Sustituye los rasgos de esos grupos en las cartas dadas."""
    enlace = Carta.rasgos.through
    existentes = {(r.grupo, r.clave): r.pk for r in Rasgo.objects.all()}
    nuevos = []
    for grupo, clave in set().union(*por_carta.values()) - set(existentes):
        ingles, espanol = rasgos.nombres(grupo, clave)
        if grupo == "coleccion":
            ingles = (nombres or {}).get(clave, clave)
        nuevos.append(Rasgo(grupo=grupo, clave=clave, nombre_en=ingles, nombre_es=espanol))
    existentes |= {(r.grupo, r.clave): r.pk for r in Rasgo.objects.bulk_create(nuevos)}
    enlace.objects.filter(carta_id__in=list(por_carta), rasgo__grupo__in=grupos).delete()
    enlace.objects.bulk_create(
        [enlace(carta_id=carta, rasgo_id=existentes[r]) for carta, propios in por_carta.items() for r in propios],
        batch_size=1000,
    )


def _leer_raza(carta, lineas):
    """Guarda cómo se imprimen en español las razas de una criatura."""
    cara = reglas.frontal(carta)
    tipo_en = (cara.get("type_line") or carta.get("type_line", "")).split(" // ")[0]
    _, _, es = (cara.get("printed_type_line") or "").partition("—")
    es = re.sub(r"\s*legendari[oa]", "", es).lower().split()
    en = [s.lower() for s in rasgos.subtipos(tipo_en)]
    if "Creature" in tipo_en and en and es:
        lineas[tuple(en), tuple(es)] += 1


def _nombrar_razas(lineas):
    """Primero las líneas con una sola raza; el resto se deduce por descarte."""
    nombres = {}
    for _ in range(3):
        votos = {}
        for (en, es), veces in lineas.items():
            if len(en) != len(es):
                continue
            nuevas = [e for e in en if e not in nombres]
            libres = [s for s in es if s not in {nombres.get(e) for e in en}]
            if len(nuevas) == 1 and len(libres) == 1:
                votos.setdefault(nuevas[0], Counter())[libres[0]] += veces
        nombres |= {clave: c.most_common(1)[0][0] for clave, c in votos.items()}
    for clave, nombre in (nombres | rasgos.RAZAS).items():
        Rasgo.objects.filter(grupo="raza", clave=clave).update(nombre_es=nombre.capitalize())


def _sin_nombre_en_espanol():
    faltan = Rasgo.objects.filter(grupo__in=("habilidad", "mecanica"), nombre_es="")
    return {r.nombre_en.lower(): r.pk for r in faltan}


def _leer_habilidades(carta, palabras, votos):
    """Compara línea a línea el texto en inglés con el impreso en español."""
    for cara in carta.get("card_faces") or [carta]:
        ingles = (cara.get("oracle_text") or "").split("\n")
        impreso = (cara.get("printed_text") or "").split("\n")
        if len(ingles) != len(impreso):
            continue
        for en, es in zip(ingles, impreso):
            clave = _inicio(en).lower()
            if clave in palabras and (nombre := _inicio(es)):
                votos.setdefault(palabras[clave], Counter())[nombre] += 1


def _inicio(linea):
    """La palabra clave con la que empieza una línea, sin coste ni número."""
    nombre = re.split(r"\s*(?:[({—,.:;]|\s[-–]\s|\d|\bX\b)", linea, maxsplit=1)[0].strip()
    return "" if nombre.startswith("¡") and not nombre.endswith("!") else nombre


def _nombrar_habilidades(votos):
    for pk, contador in votos.items():
        nombre, veces = contador.most_common(1)[0]
        # Sin una mayoría clara se queda en inglés.
        if veces * 2 > contador.total() and len(nombre) <= 40:
            Rasgo.objects.filter(pk=pk).update(nombre_es=nombre)


def _impreso(carta, campo):
    caras = carta.get("card_faces") or [carta]
    separador = "\n" if campo == "printed_text" else " // "
    return separador.join(c[campo] for c in caras if c.get(campo))


@transaction.atomic
def importar_impresiones(cartas):
    """Texto en español, rarezas, colecciones y años de cada carta."""
    conocidas = dict(Carta.objects.values_list("oracle_id", "pk"))
    ultimas, impresiones, colecciones, lineas = {}, {}, {}, Counter()
    votos, palabras = {}, _sin_nombre_en_espanol()
    for carta in cartas:
        if carta.get("lang") == "es":
            _leer_raza(carta, lineas)
            _leer_habilidades(carta, palabras, votos)
        oracle_id = carta.get("oracle_id") or reglas.frontal(carta).get("oracle_id")
        if oracle_id not in conocidas:
            continue
        if not carta.get("digital") and carta.get("set"):
            datos = {k: carta.get(k, "") for k in ("rarity", "set", "released_at")}
            datos["promo_types"] = carta.get("promo_types", [])
            # Una entrada por impresión, sin repetir por idioma.
            clave = (datos["set"], datos["released_at"], datos["rarity"], "universesbeyond" in datos["promo_types"])
            impresiones.setdefault(oracle_id, {})[clave] = datos
            colecciones[datos["set"]] = carta.get("set_name", datos["set"])
        if carta.get("lang") != "es" or not _impreso(carta, "printed_name"):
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
    Carta.objects.bulk_update(
        [Carta(pk=conocidas[o], **datos) for o, (_, datos) in ultimas.items()],
        ["nombre_es", "tipo_es", "texto_es"],
        batch_size=200,
    )
    propios = {conocidas[o]: rasgos.de_impresiones(list(i.values())) for o, i in impresiones.items()}
    _asignar(propios, rasgos.DE_IMPRESIONES, colecciones)
    _nombrar_razas(lineas)
    _nombrar_habilidades(votos)
    return len(ultimas)


@transaction.atomic
def importar_artes(cartas):
    """Las demás ilustraciones en papel de cada carta."""
    conocidas = dict(Carta.objects.values_list("oracle_id", "pk"))
    vistas = set(Arte.objects.filter(principal=True).values_list("carta_id", "ilustracion"))
    nuevos = []
    for carta in cartas:
        pk = conocidas.get(carta.get("oracle_id") or reglas.frontal(carta).get("oracle_id"))
        if not pk or carta.get("digital"):
            continue
        for arte in ilustraciones(carta):
            clave = (pk, arte["ilustracion"])
            if clave not in vistas:
                vistas.add(clave)
                nuevos.append(Arte(carta_id=pk, **arte))
    Arte.objects.filter(principal=False).delete()
    Arte.objects.bulk_create(nuevos, batch_size=500)
    return len(nuevos)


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
