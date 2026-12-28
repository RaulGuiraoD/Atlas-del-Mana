"""Enlaces a otras webs. Solo se enlaza: no se les consulta nada."""

import re
import unicodedata

EDHREC = "https://edhrec.com/commanders/"


def _trozo(nombre):
    plano = unicodedata.normalize("NFKD", nombre.split(" // ")[0]).encode("ascii", "ignore").decode().lower()
    return "-".join(re.sub(r"[^a-z0-9\s-]", "", plano).replace("-", " ").split())


def edhrec(cartas):
    # En las parejas: el Doctor delante, el trasfondo detrás y si no, alfabético.
    orden = sorted(cartas, key=lambda c: (c.es_trasfondo, not c.es_doctor, c.nombre_en))
    return EDHREC + "-".join(_trozo(c.nombre_en) for c in orden)
