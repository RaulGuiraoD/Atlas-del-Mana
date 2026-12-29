"""Lista de filtros en orden, con sus opciones."""

from .estilos import ESTILOS
from .filtros import TIPOS_PAREJA, TRAMOS_MANA
from .idioma import traducir
from .models import Rasgo
from .popularidad import hay as hay_popularidad
from .precios import fecha as hay_precios
from .rasgos import CUALQUIERA, RAREZAS, TRAMOS

# (clave, inglés, español, obligatorio)
FILTROS = [
    ("colores", "Colors", "Colores", True),
    ("mv", "Mana value", "Valor de maná", True),
    ("cantidad", "Number of commanders", "Uno o dos comandantes", True),
    ("pareja", "Pairing", "Tipo de pareja", False),
    ("raza", "Creature type", "Raza o clase", False),
    ("habilidad", "Abilities", "Habilidades", False),
    ("mecanica", "Mechanics", "Mecánicas", False),
    ("estilo", "Play style", "Estilo de juego", True),
    ("tipo", "Card type", "Tipo de carta", False),
    ("rareza", "Rarity", "Rareza", False),
    ("fuerza", "Power", "Fuerza", False),
    ("resistencia", "Toughness", "Resistencia", False),
    ("game_changer", "Game Changer", "Game Changer", False),
    ("popularidad", "Tournament popularity (cEDH)", "Popularidad en torneos (cEDH)", False),
    ("presupuesto", "Commander price", "Precio del comandante", False),
    ("universo", "Universe", "Magic o Universes Beyond", False),
    ("coleccion", "Set", "Colección", False),
    ("anio", "Year", "Año", False),
]

# valor: (inglés, español)
CUALQUIER = ("Any", "Me da igual")
FIJAS = {
    "colores": {
        "W": ("White", "Blanco"), "U": ("Blue", "Azul"), "B": ("Black", "Negro"),
        "R": ("Red", "Rojo"), "G": ("Green", "Verde"), "C": ("Colorless", "Incoloro"), "any": CUALQUIER,
    },
    "mv": {**{t: (t, t) for t in TRAMOS_MANA}, "any": CUALQUIER},
    "cantidad": {"1": ("One", "Uno"), "2": ("Two", "Dos"), "any": CUALQUIER},
    "pareja": dict(zip(TIPOS_PAREJA, [
        ("Partner", "Partner"), ("Partner with", "Partner con una carta concreta"),
        ("Partner group", "Partner de un grupo"), ("Background", "Trasfondo"),
        ("Doctor's companion", "Acompañante del Doctor"),
    ])),
    "game_changer": {"1": ("Yes", "Sí"), "0": ("No", "No")},
    "popularidad": {
        "muy": ("Top 25", "Los 25 más jugados"), "bastante": ("26 to 100", "Del 26 al 100"),
        "poco": ("Rarely played", "Se ven poco"), "nada": ("Not seen", "No aparecen"),
    },
    "presupuesto": {
        "1": ("Under €1", "Menos de 1 €"), "5": ("€1 to €5", "De 1 a 5 €"), "20": ("€5 to €20", "De 5 a 20 €"),
        "50": ("€20 to €50", "De 20 a 50 €"), "mas": ("€50 or more", "50 € o más"),
    },
}


def _guardadas(grupo, lang):
    opciones = [
        (r.clave, (r.nombre_es if lang == "es" else "") or r.nombre_en)
        for r in Rasgo.objects.filter(grupo=grupo, cartas__isnull=False).exclude(clave=CUALQUIERA).distinct()
    ]
    orden = {"rareza": list(RAREZAS), "fuerza": TRAMOS, "resistencia": TRAMOS}.get(grupo)
    if orden:
        return sorted(opciones, key=lambda o: orden.index(o[0]))
    return sorted(opciones, key=lambda o: o[1], reverse=grupo == "anio")


def _estilos(lang):
    opciones = [
        {"valor": clave, "nombre": traducir(e.nombre, lang),
         "descripcion": e.descripcion_es if lang == "es" else e.descripcion_en}
        for clave, e in ESTILOS.items()
    ]
    return [*opciones, {"valor": "any", "nombre": CUALQUIER[lang == "es"]}]


def filtros(lang, web=False):
    """El presupuesto solo va en la web (ver precios.py)."""
    indice = 1 if lang == "es" else 0
    resultado = []
    for clave, en, es, obligatorio in FILTROS:
        if clave == "popularidad" and not hay_popularidad():
            continue
        if clave == "presupuesto" and not (web and hay_precios()):
            continue
        if clave == "estilo":
            resultado.append({"clave": clave, "nombre": (en, es)[indice], "obligatorio": obligatorio,
                              "opciones": _estilos(lang)})
            continue
        if clave in FIJAS:
            opciones = [(valor, textos[indice]) for valor, textos in FIJAS[clave].items()]
        else:
            opciones = _guardadas(clave, lang)
        resultado.append({
            "clave": clave,
            "nombre": (en, es)[indice],
            "obligatorio": obligatorio,
            "opciones": [{"valor": v, "nombre": n} for v, n in opciones],
        })
    return resultado
