"""Nombres con los que se conoce cada combinación de colores."""

from .reglas import ORDEN_COLORES, identidad

SUELTOS = {"W": ("Blanco", "White"), "U": ("Azul", "Blue"), "B": ("Negro", "Black"),
           "R": ("Rojo", "Red"), "G": ("Verde", "Green")}

COMBINACIONES = {
    "WU": "Azorius", "UB": "Dimir", "BR": "Rakdos", "RG": "Gruul", "WG": "Selesnya",
    "WB": "Orzhov", "UR": "Izzet", "BG": "Golgari", "WR": "Boros", "UG": "Simic",
    "WUG": "Bant", "WUB": "Esper", "UBR": "Grixis", "BRG": "Jund", "WRG": "Naya",
    "WBG": "Abzan", "WUR": "Jeskai", "UBG": "Sultai", "WBR": "Mardu", "URG": "Temur",
    "WUBR": "Yore-Tiller", "UBRG": "Glint-Eye", "WBRG": "Dune-Brood",
    "WURG": "Ink-Treader", "WUBG": "Witch-Maw",
}


def tabla(lang="es"):
    """Identidad (en el orden de reglas.py) → nombre."""
    ingles = lang == "en"
    nombres = {"": "Colorless" if ingles else "Incoloro"}
    for letra, (es, en) in SUELTOS.items():
        nombres[letra] = f"Mono-{en if ingles else es}"
    nombres |= {identidad(letras): nombre for letras, nombre in COMBINACIONES.items()}
    nombres[ORDEN_COLORES] = "Five colours" if ingles else "Cinco colores"
    return nombres


def nombre_colores(letras, lang="es"):
    return tabla(lang)[identidad(letras)]
