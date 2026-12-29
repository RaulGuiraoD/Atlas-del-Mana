"""Qué comandantes son de combo, según los combos que se pueden montar con ellos."""

import re
from collections import Counter

from .models import Carta

# Solo lo que da un infinito o gana; un bloqueo o girar criaturas no basta.
GANA = re.compile(r"infinite|win the game|loses? the game", re.IGNORECASE)
# Cuantas menos piezas, más vale: en cuartos de punto, para no usar decimales.
PUNTOS = {2: 40, 3: 8}
RESTO = 1
CORTE = 160


def comandantes(combos):
    """oracle_id de los que llegan al corte: 4 combos de dos cartas, 20 de tres o la mezcla."""
    identidades = {
        o: set(i) for o, i in Carta.objects.filter(puede_solo=True).values_list("oracle_id", "identidad")
    }
    puntos = Counter()
    for combo in combos:
        if not combo["legalities"]["commander"]:
            continue
        if not any(GANA.search(p["feature"]["name"]) for p in combo["produces"]):
            continue
        piezas = combo["uses"]
        colores = set(combo["identity"]) - {"C"}
        obligados = {p["card"]["oracleId"] for p in piezas if p["mustBeCommander"]}
        valor = PUNTOS.get(max(2, len(piezas) + len(combo["requires"])), RESTO)
        for ident in {p["card"]["oracleId"] for p in piezas}:
            # Tiene que caber en los colores del comandante.
            if ident in identidades and colores <= identidades[ident] and obligados <= {ident}:
                puntos[ident] += valor
    return {ident for ident, total in puntos.items() if total >= CORTE}
