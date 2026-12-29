"""Características de una carta para la búsqueda por nombre."""

import re

from django.utils.html import escape
from django.utils.safestring import mark_safe

from .estilos import ESTILOS
from .idioma import t

RAREZAS = {"common": "Común", "uncommon": "Infrecuente", "rare": "Rara", "mythic": "Mítica",
           "special": "Especial", "bonus": "Especial"}


def ficha(carta):
    return {
        "mana": carta.valor_mana,
        "colores": list(carta.identidad) or ["C"],
        "combate": f"{carta.fuerza}/{carta.resistencia}" if carta.fuerza else "",
        "rareza": t(RAREZAS.get(carta.rareza, carta.rareza)),
        "game_changer": carta.game_changer,
        "estilos": sorted(ESTILOS[r.clave].titulo for r in carta.rasgos.all() if r.grupo == "estilo" and r.clave in ESTILOS),
    }


def _simbolo(encontrado):
    valor = encontrado[1]
    if valor in "WUBRGC" and len(valor) == 1:
        return f'<i class="mana mana-{valor}" role="img" aria-label="{{{valor}}}"></i>'
    if valor == "T":
        return f'<b class="simbolo" role="img" aria-label="{t("Girar esta carta")}">⟳</b>'
    return f'<b class="simbolo">{valor}</b>'


def con_simbolos(texto):
    """El texto de la carta, escapado y con sus símbolos dibujados."""
    seguro = re.sub(r"\{([A-Z0-9/]{1,5})\}", _simbolo, str(escape(texto)))
    return mark_safe(seguro.replace("\n", "<br>"))
