"""Estilos de juego (datos propios): cómo se juega un comandante.

Se asignan por el texto de la carta (voltron.py mira además cómo golpea) y por las etiquetas de Scryfall Tagger (Combo, por combos.py);
correcciones_estilos.json manda sobre ambas.
"""

import json
import re
from pathlib import Path
from typing import NamedTuple

from . import voltron
from .idioma import actual, t

CORRECCIONES = Path(__file__).with_name("correcciones_estilos.json")


class Estilo(NamedTuple):
    nombre: str
    descripcion_es: str
    descripcion_en: str
    etiquetas: str = ""
    patron: str = ""
    exige: str = ""  # Lo que debe decir la carta para que cuente la etiqueta.

    @property
    def titulo(self):
        """El nombre en el idioma de la página."""
        return t(self.nombre)

    @property
    def descripcion(self):
        return self.descripcion_en if actual() == "en" else self.descripcion_es


ESTILOS = {
    "voltron": Estilo("Voltron", "Equipar y mejorar a tu comandante para ganar con 21 de daño de comandante.",
        "Suit up your commander and win with 21 commander damage.",
        "synergy-equipment synergy-aura quick-equip", r"(?<!non-)\b(equipment|equipped|auras?)\b|commander damage"),
    "tokens": Estilo("Tokens", "Crear muchas criaturas pequeñas y potenciarlas a todas.",
        "Make lots of small creatures and pump them all.",
        "synergy-token synergy-token-creature", r"\bcreates?\b[^.]*creature tokens?"),
    "aggro": Estilo("Aggro", "Atacar pronto y sin parar.", "Attack early and often.",
        "", r"additional combat phase|creatures you control (gain|have)[^.]*(haste|menace|first strike)"
        r"|(?<!legendary )(?<!artifact )creatures you control (also )?get \+[1-9x]"
        r"|\battacking creatures? (you control )?(gets?|gains?|have|has|can't)"
        r"|whenever (a|one or more|another)[^.,]*creatures? you control( with [^.,]*)? "
        r"(attacks?|deals? combat damage to a player)"
        r"|\b(battalion|melee|battle cry|mentor|myriad|pack tactics)\b|whenever you attack\b"),
    "tribal": Estilo("Tribal", "Criaturas de un mismo tipo que se potencian entre sí.",
        "Creatures of one type that boost each other.", "typal-creature"),
    "contadores": Estilo("Contadores +1/+1", "Hacer crecer a tus criaturas con contadores.",
        "Grow your creatures with counters.", "counter-doubler", r"\+1/\+1 counters?|\bproliferate|with (a|one or more) counters? on (it|them)"
        r"|whenever you put (a|one or more) counters? on a creature|counters? are put on this creature"),
    "vehiculos": Estilo("Vehículos", "Ganar atacando con vehículos tripulados.",
        "Win by attacking with crewed vehicles.", "synergy-vehicle", r"\bvehicles?\b"),
    "aristocrats": Estilo("Aristocrats", "Sacrificar tus criaturas y cobrar cada vez que una muere.",
        "Sacrifice your creatures and profit from each death.",
        "sacrifice-outlet-creature your-sacrifice-matters",
        r"sacrifice (a|another) creature|whenever (a|another|one or more)(?![^.,]*opponents? controls?)[^.]*creatures?[^.]* dies?\b"),
    "reanimator": Estilo("Reanimator", "Llenar el cementerio y devolver las cartas más potentes.",
        "Fill your graveyard and bring back the biggest cards.",
        "reanimate", r"return[^.]*creature cards?[^.]*from[^.]*graveyard to the battlefield"
        r"|return[^.\n]*(?<!land )(creature|permanent) card[^.\n]*from your graveyard to your hand"
        r"|put into your graveyard[^.]*return that card to the battlefield"
        r"|target creature card from your graveyard on top"),
    "spellslinger": Estilo("Spellslinger", "Encadenar instantáneos y conjuros que disparan efectos.",
        "Chain instants and sorceries that trigger effects.",
        "synergy-instant", r"instant (or|and) sorcery|noncreature spell|magecraft"
        r"|\b(your|the) (first|second|third) spell (you cast )?(each turn|during)|whenever you cast a spell(?! that targets)\b"
        r"|spells? you cast[^.]*(have|has|gains?) (cascade|storm|delve)|gain cascade|sorcery spells as though"),
    "enchantress": Estilo("Enchantress", "Acumular encantamientos y robar o ganar ventaja con ellos.",
        "Stack up enchantments and draw or profit from them.",
        "synergy-enchantment", r"enchantment spells?|enchantments? you control|constellation"),
    "artefactos": Estilo("Artefactos", "Basar el mazo en artefactos y sus combinaciones.",
        "Build around artifacts and their interactions.",
        "synergy-artifact artifact-count-matters", r"artifact spells?|artifacts? you control"),
    "tierras": Estilo("Lands matter", "Jugar muchas tierras y obtener algo por cada una.",
        "Play lots of lands and get value from each.",
        "landfall extra-land land-count-matters", r"landfall|additional lands?\b|lands? you control enters"
        r"|lands? you control (each )?(becomes?|have|gets?|has)|land creatures? you control|put a land card from"
        r"|(return|put)[^.]*(?<!non)land cards?[^.]*(battlefield|graveyard to)"
        r"|discard (any number of |a )?land cards?|\bdomain\b|basic land types? among"),
    "blink": Estilo("Blink", "Exiliar y devolver criaturas para repetir sus efectos de entrada.",
        "Exile and return creatures to reuse their enter effects.",
        "flicker", r"exile[^.]*(creature|permanent)[^.]*\. ?return[^.]*to the battlefield(?! transformed)"
        r"|exile[^.]*, then return[^.]*to the battlefield(?! transformed)",
        r"(return|put)[^.]*(on)?to the battlefield(?! transformed)"),
    "lifegain": Estilo("Lifegain", "Ganar vidas y convertirlas en ventaja.", "Gain life and turn it into value.",
        "lifegain-matters", r"whenever you gain life|you gain (\d+|x|that much) life"),
    "superfriends": Estilo("Superfriends", "Reunir planeswalkers y protegerlos.",
        "Gather planeswalkers and protect them.",
        "synergy-planeswalker", r"(?<!you or )(?<!and/or )planeswalkers you control|loyalty counters?|planeswalker spells?"),
    "big-mana": Estilo("Big mana", "Acelerar el maná para lanzar cosas enormes antes de tiempo.",
        "Ramp hard to cast huge things early.",
        "mana-increaser high-mana-value-matters", r"add (\{[wubrgc]\}){3}|mana value [5-7] or greater"
        r"|lose unspent mana|don't lose this mana|\badds? (that much|x mana|an amount|(\{[wubrgc]\}){2})"
        r"|\badd [^.]*for each|\b(creature|colorless|legendary|vehicle) spells[^.]*cost \{\d\} less"),
    "robo": Estilo("Card draw", "Robar muchas cartas y sacarles partido.", "Draw lots of cards and make the most of them.",
        "draw-matters second-draw-matters", r"whenever you draw|(?<!opponent )(?<!opponent may )(?<!they )draw (three|four|five|six|seven|x|that many) cards"
        r"|draw cards equal|draws? a card for each|no maximum hand size"),
    "wheels": Estilo("Wheels", "Hacer que se descarten manos y se roben nuevas.",
        "Make hands get discarded and redrawn.",
        "wheel wheel-one-sided discard-matters", r"each player discards|discards? (their|your) hand"),
    "mill": Estilo("Mill", "Mandar cartas de la biblioteca al cementerio.",
        "Put cards from libraries into graveyards.", "mill-opponent synergy-mill", r"\bmills?\b",
        r"graveyard|\brad counter|exiles? the top (\w+ cards|half|card of target player's library)|your opponents own in exile"),
    "copias": Estilo("Copias", "Duplicar criaturas, hechizos o habilidades.",
        "Duplicate creatures, spells or abilities.",
        "copy", r"\bcopy (it|that|target)|a copy of"),
    "theft": Estilo("Theft", "Usar las criaturas y hechizos de tus oponentes.",
        "Use your opponents' creatures and spells.",
        "theft", r"gain control of[^.]*(you don't control|opponent)|cast[^.]*opponent owns"),
    "exilio": Estilo("Exile", "Exiliar cartas y lanzarlas desde allí.", "Exile cards and cast them from there.",
        "synergy-exile-cast", r"(cast|play)[^.]*from exile|exile the top[^.]*\.[^.]*may (play|cast)"),
    "control": Estilo("Control", "Frenar las amenazas y ganar a largo plazo.",
        "Stop threats and win the long game.",
        "counterspell-reusable multi-removal", r"counter target|(destroy|exile) all"
        # Quitar a repetición: una habilidad activada que no se gasta al usarla.
        r"|(^|\n)(?![^\n]*(discard this card|sacrifice this))[^\n:.]*: [^.\n]*\b(destroy|exile|deals? (\d+|x) damage to"
        r"|tap|return) (up to \w+ )?(other )?target (?!player|opponent|[^.\n]*(\bcards?\b|you control))"
        r"|(^|\n)(?![^\n]*discard this card)[^\n]*creatures? (your opponents control )?gets? -\d+/-[1-9x]"
        r"|return (up to \w+ )?(other )?target (nonland |spell or )?(permanent|creature)(?![^.]*you control)[^.]*to its owner's hand"),
    "stax": Estilo("Stax / Tax", "Poner restricciones que limitan a todos, a ti menos.",
        "Set restrictions that hurt everyone but you.",
        "tax", r"(players|opponents) can't|don't untap|(spells|abilities)[^.]*costs? \{\d\} more"
        r"|(opponents control|nonbasic lands) enter tapped|opponents control can't be activated"
        r"|only any time they could cast a sorcery|maximum hand size is reduced|\bdetain\b",
        r"unless|can't|costs?[^.]*more|(don't|doesn't) untap|enters? tapped|\bskips?\b"),
    "group-hug": Estilo("Group hug", "Dar cartas o maná a toda la mesa.", "Give cards or mana to the whole table.",
        "group-hug selective-group-hug", r"each player (may )?draws?"),
    "group-slug": Estilo("Group slug", "Hacer daño a todos los oponentes a la vez.",
        "Damage every opponent at once.",
        "group-slug", r"damage to each opponent|each opponent loses"),
    "politica": Estilo("Politics", "Pactos, votaciones e incitar a que otros se ataquen.",
        "Deals, votes and goading others into fighting.",
        "", r"\bgoads?\b|\bvotes?\b|voting|the monarch|tempting offer"),
    "pillowfort": Estilo("Pillowfort", "Hacer que atacarte no compense.", "Make attacking you not worth it.",
        "pillowfort", r"\battack(s|ed|ing)? you\b|may attack only"
        r"|prevent all combat damage that would be dealt this turn"),
    "caos": Estilo("Chaos", "Efectos aleatorios que cambian la partida.", "Random effects that swing the game.",
        "coin-flip", r"at random|flips? a coin|roll (a|one or more) (d\d+|dice)"),
    # No se deduce del texto: sale de combos.py.
    "combo": Estilo("Combo", "Juntar piezas que ganan de golpe o generan un bucle.",
        "Assemble pieces that win at once or loop."),
    "alt-win": Estilo("Alt win", "Ganar sin quitar vidas: con cartas que te dan la partida o con veneno.",
        "Win without draining life: with cards that win the game or with poison.",
        "alternate-win-condition", r"you win the game|(^|\n)infect\b"
        r"|(player|opponent)s?\b[^.]*\bpoison counter|poison counters? your opponents"),
}


def por_etiquetas(etiquetas):
    """{oracle_id: {estilo}}. Cada etiqueta incluye a sus hijas."""
    etiquetas = list(etiquetas)
    por_id = {e["id"]: e for e in etiquetas}
    por_nombre = {e["slug"]: e["id"] for e in etiquetas}
    resultado = {}
    for clave, estilo in ESTILOS.items():
        pendientes = [por_nombre[s] for s in estilo.etiquetas.split() if s in por_nombre]
        vistas = set()
        while pendientes:
            ident = pendientes.pop()
            if ident in vistas or ident not in por_id:
                continue
            vistas.add(ident)
            pendientes += por_id[ident].get("child_ids") or []
            for marca in por_id[ident]["taggings"]:
                resultado.setdefault(marca["oracle_id"], set()).add(clave)
    return resultado


def _sin_recordatorio(texto):
    return re.sub(r"\([^)]*\)", "", texto)


def por_texto(texto, nombre=""):
    texto = _sin_recordatorio(texto)
    claves = {clave for clave, e in ESTILOS.items() if e.patron and re.search(e.patron, texto, re.IGNORECASE)}
    return claves | ({"voltron"} if nombre and voltron.golpea(nombre, texto) else set())


def etiqueta_vale(clave, texto):
    """La etiqueta de la comunidad es más amplia que el estilo: en algunos, el texto tiene que acompañar."""
    exige = ESTILOS[clave].exige
    return not exige or bool(re.search(exige, _sin_recordatorio(texto), re.IGNORECASE))


def por_defecto(texto, fuerza):
    """Para los que se quedan sin ningún estilo."""
    return {"voltron"} if voltron.grande(_sin_recordatorio(texto), fuerza) else set()


def correcciones():
    return json.loads(CORRECCIONES.read_text(encoding="utf-8"))
