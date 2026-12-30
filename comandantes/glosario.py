"""Términos con su descripción. Los textos están en glosario.json y glosario_detalles.json; en inglés, en los que acaban en _en."""

import json
import unicodedata
from collections import Counter
from pathlib import Path

from .enlaces import pagina
from .estilos import ESTILOS
from .glosario_datos import Datos
from .idioma import actual, t
from .models import Carta, Rasgo
from .rasgos import CUALQUIERA

DESCRIPCIONES = {"es": Path(__file__).with_name("glosario.json"), "en": Path(__file__).with_name("glosario_en.json")}
DETALLES = {"es": Path(__file__).with_name("glosario_detalles.json"), "en": Path(__file__).with_name("glosario_detalles_en.json")}
A_MANO = Path(__file__).with_name("glosario_ejemplos.json")
EJEMPLOS = 3
SECCIONES = {
    "estilo": "Estilos de juego",
    "habilidad": "Habilidades",
    "mecanica": "Mecánicas",
    "raza": "Razas y clases",
    "pareja": "Tipos de pareja",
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
    return json.loads(DESCRIPCIONES[actual()].read_text(encoding="utf-8"))


def detalles():
    return json.loads(DETALLES[actual()].read_text(encoding="utf-8"))


def ejemplos_a_mano():
    """Las cartas elegidas para cada término; la primera es la portada y no se repite."""
    return json.loads(A_MANO.read_text(encoding="utf-8"))


def _plano(texto):
    sin_marcas = unicodedata.normalize("NFD", texto.casefold())
    return "".join(c for c in sin_marcas if not unicodedata.combining(c))


def _variados(cartas, nombres=()):
    """Las elegidas a mano y, si faltan, de la más sencilla en adelante, prefiriendo que cambien los colores y el personaje."""
    por_nombre = {c["nombre_en"].split(" // ")[0]: c for c in cartas}
    elegidas = [por_nombre[n] for n in nombres if n in por_nombre][:EJEMPLOS] or cartas[:1]
    for permitidas in range(3):
        for carta in cartas:
            if len(elegidas) == EJEMPLOS:
                return elegidas
            repeticiones = (
                any(carta["identidad"] == e["identidad"] for e in elegidas)
                + any(carta["nombre_en"].split()[0] == e["nombre_en"].split()[0] for e in elegidas)
            )
            if carta not in elegidas and repeticiones <= permitidas:
                elegidas.append(carta)
    return elegidas


def _ejemplos(grupo):
    """Las de glosario_ejemplos.json que tengan el término; el resto, las que menos valores tienen del grupo."""
    campos = ("pk", "nombre_en", "imagen", "identidad")
    a_mano = ejemplos_a_mano().get(grupo, {})
    cartas = Carta.objects.filter(prohibida=False).exclude(imagen="").order_by("nombre_en")
    if grupo == "pareja":
        return {c: _variados(list(cartas.filter(tipo_pareja=c).values(*campos)), a_mano.get(c, ())) for c in PAREJAS}
    por_pk = {c["pk"]: c for c in cartas.values(*campos)}
    filas = [
        (clave, pk) for clave, pk in
        Carta.rasgos.through.objects.filter(rasgo__grupo=grupo).values_list("rasgo__clave", "carta_id")
        if pk in por_pk
    ]
    cuantos = Counter(pk for _, pk in filas)
    por_clave = {}
    for clave, pk in sorted(filas, key=lambda f: (cuantos[f[1]], por_pk[f[1]]["nombre_en"])):
        por_clave.setdefault(clave, []).append(por_pk[pk])
    return {clave: _variados(lista, a_mano.get(clave, ())) for clave, lista in por_clave.items()}


def _ejemplo(carta):
    return {"nombre": carta["nombre_en"], "imagen": carta["imagen"], "url": pagina(carta["nombre_en"])}


def _terminos(grupo, textos):
    """(nombre, nombre en inglés, descripción, clave)"""
    if grupo == "estilo":
        return [(e.titulo, "", e.descripcion, clave) for clave, e in ESTILOS.items()]
    if grupo == "pareja":
        return [(t(n), "", textos["pareja"][c], c) for c, n in PAREJAS.items()]
    usados = Rasgo.objects.filter(grupo=grupo, cartas__isnull=False).exclude(clave=CUALQUIERA).distinct()
    ingles = actual() == "en"
    return [
        (r.nombre_en if ingles else r.nombre_es or r.nombre_en, r.nombre_en if r.nombre_es and not ingles else "",
         textos[grupo].get(r.clave) or t(SIN_DESCRIPCION), r.clave)
        for r in usados
    ]


def secciones(buscado="", abierta=""):
    textos, largos, buscado, datos = descripciones(), detalles(), _plano(buscado.strip()), Datos()
    resultado = []
    for clave, titulo in SECCIONES.items():
        ejemplos = _ejemplos(clave)
        terminos = [
            {"nombre": n, "ingles": i, "descripcion": d, "detalle": largos[clave].get(k, ""),
             "ejemplos": [_ejemplo(c) for c in ejemplos.get(k, [])], "datos": datos.de(clave, k)}
            for n, i, d, k in sorted(_terminos(clave, textos), key=lambda termino: _plano(termino[0]))
            if buscado in _plano(f"{n} {i}")
        ]
        if terminos:
            resultado.append({"clave": clave, "titulo": t(titulo), "terminos": terminos,
                              "abierta": bool(buscado) or clave == abierta})
    return resultado
