"""Descarga los archivos de Scryfall leyendo línea a línea, sin guardarlos."""

import gzip
import json
from urllib.request import Request, urlopen

INDICE = "https://api.scryfall.com/bulk-data"
CABECERAS = {"User-Agent": "buscador-comandantes/0.1", "Accept": "application/json"}


def _abrir(url):
    if not url.startswith(("https://api.scryfall.com/", "https://data.scryfall.io/")):
        raise ValueError(f"Origen no permitido: {url}")
    return urlopen(Request(url, headers=CABECERAS), timeout=120)


def indice():
    """{tipo: (fecha, url)}"""
    with _abrir(INDICE) as respuesta:
        datos = json.load(respuesta)["data"]
    return {d["type"]: (d["updated_at"], d["jsonl_download_uri"]) for d in datos}


def cartas(url):
    with _abrir(url) as respuesta, gzip.open(respuesta, "rt", encoding="utf-8") as lineas:
        for linea in lineas:
            if linea.strip():
                yield json.loads(linea)


def catalogo(nombre):
    with _abrir(f"https://api.scryfall.com/catalog/{nombre}") as respuesta:
        return set(json.load(respuesta)["data"])
