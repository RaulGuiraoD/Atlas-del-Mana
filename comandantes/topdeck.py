"""Resultados de torneos cEDH desde la API oficial de TopDeck.gg.

Sus condiciones piden citarlos allí donde se vean los datos y guardar solo lo necesario:
no se piden nombres, identificadores ni listas de los jugadores.
"""

import json
from time import sleep, time
from urllib.request import Request, urlopen

URL = "https://topdeck.gg/api/v2/tournaments"
DIAS = 180
TROZO = 30  # días por petición
MINIMO_JUGADORES = 16
ESPERA = 13  # admiten 5 peticiones por minuto


def torneos(clave, dias=DIAS):
    fin = int(time())
    inicio = fin - dias * 86400
    while inicio < fin:
        hasta = min(inicio + TROZO * 86400, fin)
        yield from _pedir(clave, inicio, hasta - 1)
        inicio = hasta
        if inicio < fin:
            sleep(ESPERA)


def _pedir(clave, inicio, fin):
    cuerpo = {
        "game": "Magic: The Gathering", "format": "EDH", "start": inicio, "end": fin,
        "participantMin": MINIMO_JUGADORES, "columns": ["wins"], "rounds": False,
    }
    cabeceras = {"Authorization": clave, "Content-Type": "application/json", "User-Agent": "el-atlas-del-mana/0.1"}
    with urlopen(Request(URL, json.dumps(cuerpo).encode(), cabeceras), timeout=120) as respuesta:
        return json.load(respuesta)
