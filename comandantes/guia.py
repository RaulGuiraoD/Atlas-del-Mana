"""La guía de uso: qué hay en la web, para qué sirve y cómo se usa.

Cada bloque tiene su demostración en templates/comandantes/guia/<clave>.html. Los números de sus
`data-paso` y `data-mano` son los de estos pasos: si se añade o quita uno, hay que cambiarlos allí.
"""

from typing import NamedTuple

from django.conf import settings
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET

from .idioma import raiz
from .memoria import Limite
from .paginas import demasiadas
from .popularidad import hay as hay_popularidad


class Bloque(NamedTuple):
    clave: str
    titulo: str
    para: str
    pasos: tuple
    enlace: tuple  # texto y dirección
    notas: tuple = ()

    @property
    def demostracion(self):
        return f"comandantes/guia/{self.clave}.html"


class Apartado(NamedTuple):
    titulo: str
    tinta: str  # la del marcapáginas, como en el glosario
    lema: str
    descripcion: str  # para los buscadores
    bloques: tuple


TODOS = "/?colores=any&mv=any&cantidad=1&estilo=any"
APARTADOS = {
    "buscar": Apartado("Buscar", "estilo", "Cuatro maneras de encontrar comandante",
             "Cómo encontrar comandante en El Atlas del Maná, paso a paso: con filtros, por su nombre, con cinco preguntas o al azar.", (
        Bloque("filtros", "Buscar con filtros", "Para encontrar comandantes que encajen con lo que quieres jugar.", (
            "Elige tus colores en el pentágono.",
            "Marca el valor de maná y si quieres uno o dos comandantes.",
            "Escoge uno o varios estilos de juego. Las láminas se pasan con las flechas.",
            "Pulsa «Buscar comandante»: salen primero los que más encajan.",
        ), ("Ir al buscador", "/"), (
            "Los cuatro filtros con asterisco son obligatorios, pero todos admiten «Me da igual».",
            "En «Si quieres afinar» hay más: raza, habilidades, mecánicas, rareza, año...",
            "Si marcas varias opciones en un filtro, basta con que cumplan una. Si usas varios filtros, tienen que cumplirlos todos.",
        )),
        Bloque("nombre", "Buscar por nombre", "Para cuando ya tienes uno en mente.", (
            "Escribe parte del nombre, en español o en inglés.",
            "Pulsa «Buscar» y sale su carta, con sus colores, su rareza y su estilo.",
        ), ("Ir al buscador", "/"), ("Si fallas en alguna letra, te proponemos los nombres más parecidos.",)),
        Bloque("elegir", "Ayúdame a elegir", "Para quien no sabe por dónde empezar.", (
            "Responde a cinco preguntas sobre cómo te gusta jugar.",
            "Pulsa «Ver mis comandantes» y te proponemos los que van contigo.",
        ), ("Hacer el cuestionario", "/cuestionario")),
        Bloque("sorpresa", "Sorpréndeme", "Para dejarlo en manos del azar.", (
            "Marca solo lo que tengas claro, o nada.",
            "Pulsa «Sorpréndeme»: salen comandantes al azar que lo cumplen.",
        ), ("Ir al buscador", "/")),
    )),
    "comandantes": Apartado("Comandantes", "habilidad", "Qué puedes hacer con cada carta",
             "Cómo leer los resultados y la página de un comandante: guardarlo, cambiar su arte, votar cómo lo juegas y ver otros parecidos.", (
        Bloque("resultados", "Los resultados", "Para comparar y quedarte con los que te gustan.", (
            "Pulsa el corazón para guardarlo en Favoritos.",
            "Si tiene más de un arte, cámbialo con las flechas de la ilustración.",
            "Pulsa «Ver comandante» para abrir su página.",
        ), ("Ver todos los comandantes", TODOS), (
            "«Cambiar filtros» vuelve al buscador con lo que habías marcado.",
            "«Compartir» sirve para enviar esa misma búsqueda a quien quieras.",
            "Las cartas de dos caras se dan la vuelta con «Girar».",
        )),
        Bloque("pagina", "La página de un comandante", "Para saber cómo se juega antes de montar el mazo.", (
            "Lee por qué va con cada estilo. Su nombre lleva al glosario.",
            "Elige cómo lo juegas tú, hasta cuatro estilos, o escríbelo.",
            "Pulsa «Votar» y confirma. Ese mismo día puedes cambiarlo o quitarlo.",
        ), ("Ver todos los comandantes", TODOS), (
            "Con diez votos empiezan a verse los porcentajes.",
            "Los votos son anónimos, tengas cuenta o no.",
            "Más abajo están sus curiosidades y cuánto se juega en torneos.",
        )),
        Bloque("parecidos", "Parecidos", "Para cuando uno te gusta, pero buscas algo distinto.", (
            "Pulsa «Parecidos» en cualquier comandante.",
            "Salen otros que se juegan de forma similar y, debajo, en qué coinciden.",
        ), ("Ver todos los comandantes", TODOS)),
    )),
    "jugar": Apartado("Jugar", "mecanica", "Para la mesa y para los torneos",
             "Cómo sortear los comandantes de una partida y consultar los más jugados en torneos cEDH, paso a paso.", (
        Bloque("partida", "Partida al azar", "Para que el azar decida con qué comandante juega cada uno.", (
            "Di cuántos vais a jugar, de uno a ocho.",
            "Apuntad los comandantes que ha traído cada uno.",
            "Pulsad «Empezar el sorteo»: cada uno saca su carta por turnos.",
            "¿No te convence? Cada jugador puede repetir una vez.",
        ), ("Montar una partida", "/partida"), ("Podéis sortear cada uno entre los suyos o mezclar los de toda la mesa.",)),
        Bloque("cedh", "Torneos cEDH", "Para ver qué se juega en Commander competitivo.", (
            "Mira los comandantes más jugados en torneos, del primero al último.",
            "Cambia a «Parejas» para ver los que van de dos en dos.",
        ), ("Ver los torneos", "/cedh"), ("Son datos de los últimos seis meses. En una mesa normal puede ser muy distinto.",)),
    )),
    "glosario": Apartado("Glosario", "raza", "El significado de cada palabra",
             "Cómo usar el glosario de Commander: estilos de juego, habilidades, mecánicas, razas y parejas, con cartas de ejemplo.", (
        Bloque("glosario", "El glosario", "Para entender cualquier palabra del juego.", (
            "Elige un marcapáginas: estilos, habilidades, mecánicas, razas o parejas.",
            "Busca la palabra en el índice o en el buscador de arriba.",
            "Lee qué significa. Las cartas de ejemplo se pasan con las flechas.",
            "Debajo tienes un enlace a todos los comandantes que la tienen.",
        ), ("Abrir el glosario", "/glosario")),
    )),
    "tuyo": Apartado("Tu Atlas", "pareja", "Lo que guardas y cómo lo ves",
             "Cómo guardar favoritos, cambiar de grimorio, usar la cuenta y enviar sugerencias en El Atlas del Maná.", (
        Bloque("favoritos", "Favoritos", "Para tener a mano los que te gustan.", (
            "Pulsa el corazón de un comandante.",
            "Los tienes todos arriba, en «Favoritos».",
            "Debajo te proponemos otros que se les parecen.",
        ), ("Ver favoritos", "/favoritos"), ("Sin cuenta, se guardan solo en ese dispositivo.",)),
        Bloque("grimorio", "Grimorios", "Para leer el Atlas a tu gusto.", (
            "Pulsa el icono de los libros, arriba, junto al idioma.",
            "Elige uno de los seis: cambian los colores, el fondo y los adornos.",
            "¿Prefieres menos movimiento? Apaga «Fondo en movimiento».",
        ), ("Ir al buscador", "/"), ("Las cartas y los resultados son los mismos en todos.",)),
        Bloque("cuenta", "Tu cuenta", "Para llevar lo tuyo a todos tus dispositivos. Es opcional.", (
            "Créala con tu correo o con Google.",
            "En «Perfil», ponte un apodo y un avatar.",
            "Entra en otro dispositivo: ahí están tus favoritos, tus artes y tu grimorio.",
        ), ("Abrir tu cuenta", "/cuenta"), ("En «Tus datos» puedes descargarlo todo o borrar la cuenta.",)),
        Bloque("sugerir", "Sugerencias", "Para avisar de un fallo o proponer algo.", (
            "Escribe qué cambiarías, de la web o de un comandante.",
            "Pulsa «Enviar». Es anónima: no pedimos nombre ni correo.",
        ), ("Envía una sugerencia", "/sugerencias")),
    )),
}


def textos():
    """Todo lo que hay que traducir."""
    for apartado in APARTADOS.values():
        yield from (apartado.titulo, apartado.lema, apartado.descripcion)
        for bloque in apartado.bloques:
            yield from (bloque.titulo, bloque.para, *bloque.pasos, bloque.enlace[0], *bloque.notas)


def _hay(clave):
    return {"cedh": hay_popularidad, "cuenta": lambda: settings.CUENTAS}.get(clave, lambda: True)()


@require_GET
def pagina(request, clave=""):
    if clave == "buscar":  # es la primera: una sola dirección
        return redirect(f"{raiz()}/guia")
    clave = clave or "buscar"
    if clave not in APARTADOS:
        raise Http404
    if not Limite().allow_request(request, None):
        return demasiadas(request)
    claves = list(APARTADOS)
    siguiente = claves[(claves.index(clave) + 1) % len(claves)]
    contexto = {
        "clave": clave, "apartado": APARTADOS[clave], "apartados": APARTADOS, "bloques": [b for b in APARTADOS[clave].bloques if _hay(b.clave)],
        "siguiente": siguiente, "titulo_siguiente": APARTADOS[siguiente].titulo,
    }
    return render(request, "comandantes/guia.html", contexto)
