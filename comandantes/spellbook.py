"""Combos de Commander Spellbook, desde el archivo completo que publican para esto.

Piden no recorrer su API para bajarlo todo y citarlos con enlace (pie de la web).
"""

import gzip
import json
from codecs import getincrementaldecoder
from urllib.request import Request, urlopen

URL = "https://json.commanderspellbook.com/variants.json.gz"
BLOQUE = 1 << 20
INICIO = '"variants":'


def combos():
    """Uno a uno: descomprimido ocupa más de 800 MB."""
    leer = json.JSONDecoder().raw_decode
    peticion = Request(URL, headers={"User-Agent": "el-atlas-del-mana/0.1"})
    with urlopen(peticion, timeout=300) as respuesta, gzip.open(respuesta) as archivo:
        decodificar = getincrementaldecoder("utf-8")().decode
        texto, dentro = "", False
        while bloque := archivo.read(BLOQUE):
            texto += decodificar(bloque)
            if not dentro:
                _, hallado, resto = texto.partition(INICIO)
                if not hallado or "[" not in resto:
                    continue
                texto, dentro = resto.partition("[")[2], True
            posicion = 0
            while True:
                while posicion < len(texto) and texto[posicion] in " \r\n\t,":
                    posicion += 1
                if texto[posicion:posicion + 1] == "]":
                    return
                try:
                    combo, posicion = leer(texto, posicion)
                except ValueError:
                    break  # falta el resto en el siguiente bloque
                yield combo
            texto = texto[posicion:]
    raise ValueError("El archivo de combos está incompleto o ha cambiado de formato.")
