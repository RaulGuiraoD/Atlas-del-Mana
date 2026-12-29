"""Unos pocos comandantes de colores variados, para quien lo ha dejado todo en «Me da igual»."""

import random

MUESTRA = 12


def variar(identidades, semilla):
    """MUESTRA claves de {claves: identidad}: primero una de cada color y sin repetir carta."""
    claves = sorted(identidades)
    random.Random(semilla).shuffle(claves)
    elegidas, colores, cartas = [], set(), set()
    for solo_colores_nuevos in (True, False):
        for ids in claves:
            if len(elegidas) == MUESTRA:
                return elegidas
            if cartas & set(ids) or (solo_colores_nuevos and identidades[ids] in colores):
                continue
            elegidas.append(ids)
            colores.add(identidades[ids])
            cartas.update(ids)
    return elegidas
