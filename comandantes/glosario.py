"""Términos con su descripción. Los textos están en glosario.json."""

import json
import unicodedata
from collections import Counter
from pathlib import Path

from .estilos import ESTILOS
from .models import Carta, Rasgo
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


def _ejemplos(grupo):
    """La carta más sencilla de cada término: la que menos valores tiene del grupo."""
    if grupo == "pareja":
        cartas = Carta.objects.filter(prohibida=False).exclude(imagen="").order_by("nombre_en")
        return {c: cartas.filter(tipo_pareja=c).first() for c in PAREJAS}
    filas = list(
        Carta.rasgos.through.objects.filter(rasgo__grupo=grupo, carta__prohibida=False)
        .exclude(carta__imagen="")
        .values_list("rasgo__clave", "carta_id", "carta__nombre_en")
    )
    cuantos = Counter(carta for _, carta, _ in filas)
    elegidas = {}
    for clave, carta, nombre in sorted(filas, key=lambda f: (cuantos[f[1]], f[2])):
        elegidas.setdefault(clave, carta)
    cartas = Carta.objects.in_bulk(elegidas.values())
    return {clave: cartas[pk] for clave, pk in elegidas.items()}


def _ejemplo(carta):
    if not carta:
        return None
    return {"nombre": carta.nombre_es or carta.nombre_en, "imagen": carta.imagen, "url": carta.url_scryfall}


def _terminos(grupo, textos):
    """(nombre, nombre en inglés, descripción, clave)"""
    if grupo == "estilo":
        return [(e.nombre, "", e.descripcion_es, clave) for clave, e in ESTILOS.items()]
    if grupo == "pareja":
        return [(n, "", textos["pareja"][c], c) for c, n in PAREJAS.items()]
    usados = Rasgo.objects.filter(grupo=grupo, cartas__isnull=False).exclude(clave=CUALQUIERA).distinct()
    return [
        (r.nombre_es or r.nombre_en, r.nombre_en if r.nombre_es else "",
         textos[grupo].get(r.clave, SIN_DESCRIPCION), r.clave)
        for r in usados
    ]


def secciones(buscado="", abierta=""):
    textos, buscado = descripciones(), _plano(buscado.strip())
    resultado = []
    for clave, titulo in SECCIONES.items():
        ejemplos = _ejemplos(clave)
        terminos = [
            {"nombre": n, "ingles": i, "descripcion": d, "ejemplo": _ejemplo(ejemplos.get(k))}
            for n, i, d, k in sorted(_terminos(clave, textos), key=lambda t: _plano(t[0]))
            if buscado in _plano(f"{n} {i}")
        ]
        if terminos:
            resultado.append({"clave": clave, "titulo": titulo, "terminos": terminos,
                              "abierta": bool(buscado) or clave == abierta})
    return resultado
