"""Términos con su descripción. Los textos están en glosario.json."""

import json
import unicodedata
from pathlib import Path

from .estilos import ESTILOS
from .models import Rasgo
from .rasgos import CUALQUIERA

DESCRIPCIONES = Path(__file__).with_name("glosario.json")
SECCIONES = {
    "estilo": "Estilos de juego",
    "pareja": "Tipos de pareja",
    "habilidad": "Habilidades",
    "mecanica": "Mecánicas",
    "raza": "Razas y clases",
}
PAREJAS = {
    "partner": "Partner",
    "partner_con": "Partner con una carta concreta",
    "partner_grupo": "Partner de un grupo",
    "trasfondo": "Trasfondo",
    "doctor": "Acompañante del Doctor",
}
SIN_DESCRIPCION = "Todavía sin descripción."


def descripciones():
    return json.loads(DESCRIPCIONES.read_text(encoding="utf-8"))


def _plano(texto):
    sin_marcas = unicodedata.normalize("NFD", texto.casefold())
    return "".join(c for c in sin_marcas if not unicodedata.combining(c))


def _terminos(grupo, textos):
    """(nombre, nombre en inglés, descripción)"""
    if grupo == "estilo":
        return [(e.nombre, "", e.descripcion_es) for e in ESTILOS.values()]
    if grupo == "pareja":
        return [(n, "", textos["pareja"][c]) for c, n in PAREJAS.items()]
    usados = Rasgo.objects.filter(grupo=grupo, cartas__isnull=False).exclude(clave=CUALQUIERA).distinct()
    return [
        (r.nombre_es or r.nombre_en, r.nombre_en if r.nombre_es else "",
         textos[grupo].get(r.clave, SIN_DESCRIPCION))
        for r in usados
    ]


def secciones(buscado="", abierta=""):
    textos, buscado = descripciones(), _plano(buscado.strip())
    resultado = []
    for clave, titulo in SECCIONES.items():
        terminos = [
            {"nombre": n, "ingles": i, "descripcion": d}
            for n, i, d in sorted(_terminos(clave, textos), key=lambda t: _plano(t[0]))
            if buscado in _plano(f"{n} {i}")
        ]
        if terminos:
            resultado.append({"clave": clave, "titulo": titulo, "terminos": terminos,
                              "abierta": bool(buscado) or clave == abierta})
    return resultado
