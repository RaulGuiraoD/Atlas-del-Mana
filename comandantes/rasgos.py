"""Rasgos por los que se filtra, sacados de los datos de Scryfall."""

import re

from . import reglas

CUALQUIERA = "*"  # raza de los cambiaformas

# clave de Scryfall: nombre impreso en español
HABILIDADES = {
    "Flying": "Vuela", "First strike": "Daña primero", "Double strike": "Daña dos veces",
    "Deathtouch": "Toque mortal", "Haste": "Prisa", "Hexproof": "Antimaleficio",
    "Indestructible": "Indestructible", "Lifelink": "Vínculo vital", "Menace": "Amenaza",
    "Reach": "Alcance", "Trample": "Arrolla", "Vigilance": "Vigilancia", "Ward": "Rebatir",
    "Defender": "Defensor", "Flash": "Destello", "Prowess": "Destreza", "Protection": "Protección",
    "Shroud": "", "Storm": "Tormenta", "Cascade": "Cascada",
}

# clave: (inglés, español, palabras clave, patrón en el texto)
MECANICAS = {
    "energia": ("Energy", "Energía", (), r"\{E\}"),
    "mutar": ("Mutate", "Mutación", ("Mutate",), None),
    "amasar": ("Amass", "Enrolar", ("Amass",), None),
    "movilizar": ("Mobilize", "Movilizar", ("Mobilize",), None),
    "sacrificio": ("Sacrifice", "Sacrificio", (), r"[Ss]acrifices? (a|an|another|two|three|X|any number)\b"),
    "fichas": ("Tokens", "Fichas", (), r"[Cc]reates? [^.]*\btokens?\b"),
    "contadores": ("+1/+1 counters", "Contadores +1/+1", (), r"\+1/\+1 counter"),
    "proliferar": ("Proliferate", "Proliferar", ("Proliferate",), None),
    "tesoros": ("Treasures", "Tesoros", ("Treasure",), None),
    "comida": ("Food", "Comida", ("Food",), None),
    "investigar": ("Investigate", "Investigar", ("Investigate",), None),
    "aterrizaje": ("Landfall", "Aterrizaje", ("Landfall",), None),
    "cementerio": ("Graveyard", "Cementerio", (), r"from (your|a) graveyard"),
    "moler": ("Mill", "Moler", ("Mill",), None),
    "adivinar": ("Scry", "Adivinar", ("Scry",), None),
    "escrutar": ("Surveil", "Escrutar", ("Surveil",), None),
    "incitar": ("Goad", "Incitar", ("Goad",), None),
    "ciclo": ("Cycling", "Ciclo", ("Cycling",), None),
    "ninjutsu": ("Ninjutsu", "Ninjutsu", ("Ninjutsu",), None),
    "convocar": ("Convoke", "Convocar", ("Convoke",), None),
    "monarca": ("Monarch", "Monarca", (), r"the monarch"),
    "experiencia": ("Experience", "Experiencia", (), r"experience counter"),
    "veneno": ("Poison", "Veneno", ("Infect", "Toxic"), r"poison counter"),
}

TIPOS = {
    "criatura": ("Creature", "Criatura"),
    "artefacto": ("Artifact", "Artefacto"),
    "encantamiento": ("Enchantment", "Encantamiento"),
    "planeswalker": ("Planeswalker", "Planeswalker"),
    "vehiculo": ("Vehicle", "Vehículo"),
    "nave": ("Spacecraft", "Nave espacial"),
}

RAREZAS = {
    "common": ("Common", "Común"),
    "uncommon": ("Uncommon", "Infrecuente"),
    "rare": ("Rare", "Rara"),
    "mythic": ("Mythic", "Mítica"),
    "special": ("Special", "Especial"),
}

TRAMOS = ["0-2", "3-4", "5-6", "7+", "variable"]
UNIVERSOS = {"magic": ("Magic", "Magic"), "ub": ("Universes Beyond", "Universes Beyond")}

DE_CARTA = ("raza", "habilidad", "mecanica", "tipo", "fuerza", "resistencia")
DE_IMPRESIONES = ("rareza", "coleccion", "anio", "universo")


def subtipos(linea_de_tipo):
    _, _, resto = linea_de_tipo.partition(" — ")
    return resto.replace("Time Lord", "Time-Lord").split()


def _tramo(valor):
    if not valor.isdigit():
        return "variable"
    numero = int(valor)
    return "0-2" if numero <= 2 else "3-4" if numero <= 4 else "5-6" if numero <= 6 else "7+"


def de_carta(carta):
    """{(grupo, clave)}"""
    cara = reglas.frontal(carta)
    tipo = cara.get("type_line") or carta.get("type_line", "")
    palabras = set(carta.get("keywords", []))
    # Sin el texto recordatorio, que daría falsos positivos.
    texto = re.sub(r"\([^)]*\)", "", reglas.texto(carta))

    rasgos = {("tipo", clave) for clave, (ingles, _) in TIPOS.items() if ingles in tipo}
    if "Creature" in tipo:
        rasgos |= {("raza", s.lower()) for s in subtipos(tipo)}
    if "Changeling" in palabras:
        rasgos.add(("raza", CUALQUIERA))
    rasgos |= {("habilidad", p.lower()) for p in palabras if p in HABILIDADES}
    for clave, (_, _, propias, patron) in MECANICAS.items():
        if palabras.intersection(propias) or (patron and re.search(patron, texto)):
            rasgos.add(("mecanica", clave))
    for grupo, campo in (("fuerza", "power"), ("resistencia", "toughness")):
        if valor := cara.get(campo) or carta.get(campo):
            rasgos.add((grupo, _tramo(valor)))
    return rasgos


def de_impresiones(impresiones):
    rasgos = set()
    for i in impresiones:
        rasgos.add(("rareza", i["rarity"]))
        rasgos.add(("coleccion", i["set"]))
        rasgos.add(("anio", i["released_at"][:4]))
    primera = min(impresiones, key=lambda i: i["released_at"])
    rasgos.add(("universo", "ub" if "universesbeyond" in primera.get("promo_types", []) else "magic"))
    return rasgos


def nombres(grupo, clave):
    """(inglés, español) de los rasgos con nombre fijo."""
    if grupo == "habilidad":
        ingles = next(h for h in HABILIDADES if h.lower() == clave)
        return ingles, HABILIDADES[ingles]
    if grupo == "mecanica":
        return MECANICAS[clave][:2]
    fijos = {"tipo": TIPOS, "rareza": RAREZAS, "universo": UNIVERSOS}
    if clave in fijos.get(grupo, {}):
        return fijos[grupo][clave]
    if grupo == "raza":
        return clave.title().replace("Time-Lord", "Time Lord"), ""
    return clave, ""
