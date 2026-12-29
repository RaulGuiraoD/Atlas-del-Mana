"""«Ayúdame a elegir»: cinco preguntas que acaban en una búsqueda."""

from typing import NamedTuple

from .busqueda import buscar
from .filtros import Filtros
from .idioma import t


class Opcion(NamedTuple):
    valor: str
    texto: str
    filtros: dict

    @property
    def titulo(self):
        return t(self.texto)


class Pregunta(NamedTuple):
    clave: str
    texto: str
    opciones: list
    varias: bool = False

    @property
    def titulo(self):
        return t(self.texto)


def _estilos(valor, texto, *estilos):
    return Opcion(valor, texto, {"estilo": list(estilos)})


PREGUNTAS = [
    Pregunta("victoria", "¿Cómo te gustaría ganar?", [
        _estilos("atacar", "A golpes, con mi comandante bien equipado", "voltron", "aggro"),
        _estilos("ejercito", "Con un ejército de criaturas", "tokens", "tribal"),
        _estilos("combo", "Encajando piezas hasta que todo estalla", "combo", "alt-win"),
        _estilos("control", "Sin prisa, controlando la partida", "control", "pillowfort"),
    ]),
    Pregunta("turno", "¿Qué disfrutas más en tu turno?", [
        _estilos("hechizos", "Lanzar un hechizo tras otro", "spellslinger", "robo"),
        _estilos("cementerio", "Sacarle partido a lo que muere", "reanimator", "aristocrats"),
        _estilos("crecer", "Crecer poco a poco: tierras y contadores", "tierras", "contadores", "big-mana"),
        _estilos("trastos", "Montar máquinas con artefactos y encantamientos", "artefactos", "enchantress"),
    ]),
    Pregunta("mesa", "¿Y con el resto de la mesa?", [
        _estilos("pactar", "Pacto, negocio y reparto regalos", "politica", "group-hug"),
        _estilos("lio", "Me gusta liarla", "caos", "group-slug", "theft"),
        _estilos("pelear", "Voy de frente", "aggro"),
        _estilos("mio", "Voy a lo mío", "lifegain", "blink"),
    ]),
    Pregunta("colores", "¿Qué te atrae más? Marca uno o varios", [
        Opcion("W", "El orden y la defensa (blanco)", {}),
        Opcion("U", "El saber y el engaño (azul)", {}),
        Opcion("B", "El poder a cualquier precio (negro)", {}),
        Opcion("R", "El impulso y el fuego (rojo)", {}),
        Opcion("G", "La naturaleza y las bestias (verde)", {}),
        Opcion("any", "Me da igual", {}),
    ], varias=True),
    Pregunta("ritmo", "¿Cuándo quieres tener a tu comandante en mesa?", [
        Opcion("pronto", "Cuanto antes", {"mv": "1-2,3"}),
        Opcion("medio", "A media partida", {"mv": "4,5"}),
        Opcion("tarde", "Tarde, pero que impresione", {"mv": "5,6+"}),
        Opcion("igual", "Me da igual", {"mv": "any"}),
    ]),
]


def elegidas(consulta):
    """Opciones marcadas por pregunta, o None si falta alguna o hay un valor raro."""
    resultado = {}
    for pregunta in PREGUNTAS:
        valores = consulta.getlist(pregunta.clave)
        opciones = [o for o in pregunta.opciones if o.valor in valores]
        if not opciones or len(opciones) != len(valores) or (not pregunta.varias and len(valores) > 1):
            return None
        resultado[pregunta.clave] = opciones
    return resultado


def proponer(respuestas):
    """Parámetros de búsqueda. Si no sale nada, afloja el maná, los colores y el estilo."""
    estilos, mv, colores = [], "any", []
    for opciones in respuestas.values():
        for opcion in opciones:
            estilos += [e for e in opcion.filtros.get("estilo", []) if e not in estilos]
            mv = opcion.filtros.get("mv", mv)
    colores = [o.valor for o in respuestas["colores"]]
    datos = {
        "colores": "any" if "any" in colores else "".join(colores),
        "mv": mv, "cantidad": "1", "estilo": ",".join(estilos), "exacto": "1",
    }
    for clave, valor in ((None, None), ("mv", "any"), ("exacto", "0"), ("estilo", "any")):
        if clave:
            datos[clave] = valor
        filtros = Filtros(data=datos)
        filtros.is_valid(raise_exception=True)
        if buscar(filtros.validated_data)[0]:
            break
    return {
        "colores": ["any"] if datos["colores"] == "any" else list(datos["colores"]),
        "mv": datos["mv"].split(","),
        "cantidad": datos["cantidad"],
        "estilo": datos["estilo"].split(","),
        "exacto": datos["exacto"],
    }
