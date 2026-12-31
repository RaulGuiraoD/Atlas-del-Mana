"""La web en español y, bajo /en, en inglés. El nombre de las cartas va siempre en inglés.

Los textos se escriben en español; textos_en.json tiene cada uno con su traducción.
"""

import json
from functools import cache
from pathlib import Path

from django.utils.functional import lazy
from django.utils.translation import get_language

TEXTOS = Path(__file__).with_name("textos_en.json")
INGLES = "/en"


@cache
def textos():
    return json.loads(TEXTOS.read_text(encoding="utf-8"))


def actual():
    return "en" if (get_language() or "").startswith("en") else "es"


def raiz():
    """Lo que va delante de las direcciones propias."""
    return INGLES if actual() == "en" else ""


def traducir(texto, lang):
    return textos().get(texto, texto) if lang == "en" else texto


def t(texto, **datos):
    """El texto en el idioma de la página, con sus huecos {nombre} rellenos."""
    texto = traducir(texto, actual())
    return texto.format(**datos) if datos else texto


t_luego = lazy(t, str)  # para lo que se escribe antes de saber el idioma


def lista(cosas, enlace="y"):
    """«a, b y c»."""
    *primeras, ultima = cosas
    return f"{', '.join(primeras)} {t(enlace)} {ultima}" if primeras else ultima


def sin_prefijo(ruta):
    if ruta == INGLES or ruta.startswith(f"{INGLES}/"):
        ruta = ruta.removeprefix(INGLES)
    return "/" + ruta.lstrip("/")  # «//otra.web» llevaría fuera


def contexto(request):
    """Para todas las plantillas."""
    lang = actual()
    ruta = sin_prefijo(request.path)
    consulta = request.GET.copy()
    consulta.pop("lang", None)  # de enlaces antiguos
    return {
        "idioma": lang, "ingles": lang == "en", "raiz": raiz(),
        "ruta_es": ruta, "ruta_en": INGLES + ruta,
        "otro_idioma": (ruta if lang == "en" else INGLES + ruta) + (f"?{consulta.urlencode()}" if consulta else ""),
    }
