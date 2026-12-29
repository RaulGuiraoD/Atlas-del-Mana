"""Entender una sugerencia sin IA: si es basura, si trata de Magic o de la web, y de qué."""

import re
import unicodedata

from .estilos import ESTILOS
from .models import Carta, Rasgo
from .nombres import sin_acentos

ENLACE = re.compile(r"https?:|www\.|\w\.(?:com|net|org|info|io|ru|xyz|top|shop|site|online|link|click|gg|es)\b", re.IGNORECASE)

# Principios de palabra, sin acentos. En caso de empate gana el primero.
TEMAS = {
    "error": "error fallo falla bug roto rota rompe incorrect equivoca mal funciona",
    "estilos": "estilo style",
    "buscador": "busca busqueda filtr resultado search",
    "diseno": "disen fondo grimorio letra tipograf animacion boton color oscur logo pantalla movil tablet estetic",
    "idea": "anad idea podri estaria gustaria propon propong nuevo nueva molaria sugier",
}
# Con una de estas ya habla de la web o de Magic; «podría» o «nueva» no bastan.
CONOCIDAS = (
    "error bug estilo buscador busqueda filtr disen grimorio boton web pagina favorit glosario cuestionario partida "
    "carta mazo comandante commander mana magic torneo cedh coleccion edicion arte ilustracion trasfondo partner "
    "criatura hechizo conjuro planeswalker scryfall edhrec atlas card deck website search style"
)


def limpiar(texto):
    """Una sola línea, sin caracteres invisibles ni de control."""
    visible = "".join(" " if c.isspace() else c for c in unicodedata.normalize("NFC", texto)
                      if c.isspace() or not unicodedata.category(c).startswith("C"))
    return " ".join(visible.split())


def basura(texto):
    """Por qué no se admite, o None."""
    if ENLACE.search(texto):
        return "No se admiten enlaces. Cuéntalo con palabras."
    palabras = _palabras(texto)
    letras = sum(c.isalpha() for c in texto)
    repetidas = len(palabras) >= 5 and len(set(palabras)) <= len(palabras) / 4
    if re.search(r"(\S)\1{5,}", texto) or letras < len(texto.replace(" ", "")) / 2 or repetidas or any(len(p) > 40 for p in palabras):
        return "No se entiende lo que has escrito. Cuéntalo con otras palabras."
    return None


def _palabras(texto):
    return re.findall(r"\w+", sin_acentos(texto))


def _empiezan(palabras, principios):
    return sum(p.startswith(tuple(principios.split())) for p in palabras)


def _nombra(frase, nombres):
    return any(f" {' '.join(_palabras(n))} " in frase for n in nombres if len(n) > 3)


def _cartas():
    """El nombre entero y el corto: «Krenko, Mob Boss» y «Krenko»."""
    for nombres in Carta.objects.values_list("nombre_en", "nombre_es"):
        for nombre in filter(None, nombres):
            yield nombre
            yield nombre.split(",")[0]


def clasificar(texto):
    palabras = _palabras(texto)
    if not palabras:
        return "dudosa"
    frase = f" {' '.join(palabras)} "
    nombra_estilo = _nombra(frase, (e.nombre for e in ESTILOS.values()))
    puntos = {tema: _empiezan(palabras, principios) for tema, principios in TEMAS.items()}
    puntos["estilos"] += nombra_estilo
    if not (nombra_estilo or _empiezan(palabras, CONOCIDAS) or _nombra(frase, _terminos()) or _nombra(frase, _cartas())):
        return "dudosa"
    mejor = max(puntos, key=puntos.get)
    return mejor if puntos[mejor] else "idea"


def _terminos():
    # Sin razas: «gato» o «humano» se dicen hablando de cualquier cosa.
    for nombres in Rasgo.objects.filter(grupo__in=["habilidad", "mecanica"]).values_list("nombre_en", "nombre_es"):
        yield from filter(None, nombres)
