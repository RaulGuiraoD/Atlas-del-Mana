"""Tipo y texto de cada carta en español: el impreso y, si no lo hay, traducción propia.

textos_cartas_es.json tiene cada frase en inglés con su traducción.
"""

import json
import re
from functools import cache
from pathlib import Path

ARCHIVO = Path(__file__).with_name("textos_cartas_es.json")
RECORDATORIO = re.compile(r"(\([^()]*\))")
EN_INGLES = re.compile(r"\b(the|you|your|creature|whenever|with|of|card)\b", re.I)
CLASES = {
    "Creature": ("Criatura", "a"), "Artifact Creature": ("Criatura artefacto", "a"),
    "Enchantment Creature": ("Criatura encantamiento", "a"), "Land": ("Tierra", "a"),
    "Artifact": ("Artefacto", "o"), "Enchantment": ("Encantamiento", "o"), "Planeswalker": ("Planeswalker", "o"),
    "Instant": ("Instantáneo", "o"), "Sorcery": ("Conjuro", "o"),
}


@cache
def _textos():
    return json.loads(ARCHIVO.read_text(encoding="utf-8"))


def _trozo(trozo):
    if trozo == ".":
        return trozo
    if trozo in _textos()["frases"]:
        return _textos()["frases"][trozo]
    habilidades = [_textos()["habilidades"].get(h.strip().lower()) for h in trozo.split(",")]
    if not all(habilidades):
        return None
    primera, *resto = habilidades
    return ", ".join([primera, *(h[0].lower() + h[1:] for h in resto)]) + "."


def traducir(texto):
    """El texto entero en español, o None: nunca a medias."""
    lineas = []
    for linea in texto.split("\n"):
        trozos = [_trozo(p.strip()) for p in RECORDATORIO.split(linea) if p.strip()]
        if None in trozos:
            return None
        lineas.append(re.sub(r" (?=\.( |$))", "", " ".join(trozos)))
    return "\n".join(lineas)


def _impreso_sirve(carta):
    """Algunas impresiones llegan en inglés o sin la segunda cara."""
    largo = len(RECORDATORIO.sub("", carta.texto_en)) * 0.6
    return bool(carta.texto_es) and len(EN_INGLES.findall(carta.texto_es)) <= 3 and len(carta.texto_es) >= largo


def _simbolo(encontrado, ingles):
    """«{1U}» o «{(u/p)}», como llegan algunos, pasan a «{1}{U}» y «{U/P}»."""
    dentro = encontrado[1].upper()
    if not re.fullmatch(r"[\dWUBRGCP/()]+", dentro):
        return encontrado[0]
    partes = re.findall(r"[WUBRG2]/[WUBRGP]|\d+|[WUBRGC]", dentro)
    sueltas = "".join(f"{{{p}}}" for p in partes)
    *numero, uno, otro = ["", *partes] if len(partes) > 1 else ["", "", ""]
    hibrido = "".join(f"{{{n}}}" for n in numero if n) + f"{{{uno}/{otro}}}"
    return hibrido if sueltas not in ingles and hibrido in ingles else sueltas


def _limpiar(texto, ingles):
    texto = re.sub(r"\{([^}]+)\}", lambda e: _simbolo(e, ingles), texto)
    texto = re.sub(r"^\* ", "• ", texto, flags=re.M)
    return re.sub(r"^(¡Enciende el motor)$", r"\1!", texto, flags=re.M)


def texto(carta):
    if not carta.texto_en:
        return ""
    if _impreso_sirve(carta):
        return _limpiar(carta.texto_es, carta.texto_en)
    return traducir(carta.texto_en) or carta.texto_en


def propia(carta):
    """Si lo que se lee es traducción nuestra."""
    return bool(carta.texto_en) and not _impreso_sirve(carta) and traducir(carta.texto_en) is not None


def falta(carta):
    return bool(carta.texto_en) and not _impreso_sirve(carta) and traducir(carta.texto_en) is None


def _cara(cara):
    clase, _, subtipos = cara.partition(" — ")
    palabras = clase.split()
    legendaria, nevada = "Legendary" in palabras, "Snow" in palabras
    nombre, genero = CLASES.get(" ".join(p for p in palabras if p not in ("Legendary", "Snow")), (None, ""))
    if not nombre:
        return cara
    nombre += f" nevad{genero}" * nevada + f" legendari{genero}" * legendaria
    if not subtipos:
        return nombre
    tipos = _textos()["tipos"]
    # En español, la clase va antes que la raza: «Druida elfo».
    subtipos = [tipos.get(s, s) for s in re.findall(r"Time Lord|\S+", subtipos)][::-1]
    if "Creature" in palabras:
        subtipos[1:] = [s if s == "Señor del Tiempo" else s[0].lower() + s[1:] for s in subtipos[1:]]
    return f"{nombre} — {' '.join(subtipos)}"


def tipo(carta):
    impreso = re.sub(r" [-–] ", " — ", carta.tipo_es)
    if impreso and "legendari" in impreso and impreso.count("//") == carta.tipo_en.count("//"):
        return impreso
    return " // ".join(_cara(c) for c in carta.tipo_en.split(" // "))
