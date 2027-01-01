"""Todos los textos de la web que hay que traducir, sacados del código y de las plantillas."""

import re
from pathlib import Path

from comandantes import catalogo, cuestionario, curiosidades, estilos, explicaciones, ficha, glosario, guia, legal, motivos, paginas
from comandantes.models import Sugerencia

CARPETA = Path(__file__).resolve().parent.parent
CUENTAS = CARPETA.parent / "cuentas"
COMILLAS = r'"((?:[^"\\]|\\.)*)"' + r"|'((?:[^'\\]|\\.)*)'"
# Ya están en inglés o son nombres propios.
IGUALES = {"Atlas", "General", "Game Changer", "Cookies"}


def _entre_comillas(trozo):
    return [a or b for a, b in re.findall(COMILLAS, trozo)]


def de_plantillas():
    hallados = set()
    for archivo in [*(CARPETA / "templates").rglob("*.html"), *(CUENTAS / "templates").rglob("*.*")]:
        if "admin" in archivo.parts:
            continue
        texto = archivo.read_text(encoding="utf-8")
        for etiqueta, dentro in re.findall(r"\{% (t|cuantos) (.*?) %\}", texto):
            hallados |= set(_entre_comillas(dentro)[:2 if etiqueta == "cuantos" else 1])
        for dentro in re.findall(r"\{% include (.*?) %\}", texto):
            hallados |= {v for v in re.findall(r'(?:titulo|descripcion|lema|texto)="([^"]*)"', dentro)}
    return hallados


def de_python():
    hallados = set()
    for archivo in [*CARPETA.glob("*.py"), *CUENTAS.glob("*.py")]:
        for a, si, no in re.findall(r'\bt(?:_luego)?\(\s*"([^"]+)"(?: if [^"\n]*(?:"[^"]*")?[^"\n]* else "([^"]+)")?()', archivo.read_text(encoding="utf-8")):
            hallados |= {x for x in (a, si, no) if x}
    return hallados


def de_listas():
    hallados = {e.nombre for e in estilos.ESTILOS.values()}
    hallados |= {causa[1] for causas in explicaciones.CAUSAS.values() for causa in causas if causa}
    hallados |= {p.texto for p in cuestionario.PREGUNTAS} | {o.texto for p in cuestionario.PREGUNTAS for o in p.opciones}
    hallados |= {*glosario.SECCIONES.values(), *glosario.PAREJAS.values(), glosario.SIN_DESCRIPCION, *motivos.PAREJAS.values()}
    hallados |= {*curiosidades.RAREZAS.values(), *curiosidades.SUELTOS.values(), *ficha.RAREZAS.values(), *Sugerencia.MOTIVOS.values()}
    hallados |= {texto for par in legal.APARTADOS.values() for texto in par}
    hallados |= set(guia.textos())
    basura = (CARPETA / "temas.py").read_text(encoding="utf-8")
    hallados |= set(re.findall(r'return "(No [^"]+)"', basura))
    hallados |= {"menos que", "más que", "más o menos como", "y", "e", "o", paginas.DESCRIPCION}
    hallados |= {f"De los {{n}} {{color}}, ningún otro {v} {{estilos}}." for v in ("reúne", "se juega como")}
    hallados |= {f"De los {{n}} {{color}}, solo {{otros}} también {v} {{estilos}}." for v in ("reúne", "reúnen", "se juega como", "se juegan como")}
    hallados |= {"Ningún otro comandante tiene protección contra {contra}.", "Solo comparte la protección contra {contra} con {otros}.",
                 "No hay otro comandante {que}.", "Aparte de {otros}, no hay más comandantes {que}."}
    return hallados


def todos():
    return de_plantillas() | de_python() | de_listas()


def huecos(texto):
    return sorted(re.findall(r"\{\w+\}", texto))
