"""El estilo Voltron según lo que hace el propio comandante al golpear."""

import re

EVASION = re.compile(
    r"\b(flying|trample|double strike|menace|horsemanship|shadow|skulk|fear|intimidate|hexproof|shroud"
    r"|indestructible|protection from|can't be blocked)\b", re.IGNORECASE)
# Las mismas palabras, pero como habilidad de la propia carta y no de otras.
PROPIA = re.compile(rf"^(?:[\w ]+, )*{EVASION.pattern}", re.IGNORECASE | re.MULTILINE)
FUERZA_GRANDE = 5


def _alias(nombre):
    """Las cartas se llaman a sí mismas por el nombre entero o por el principio."""
    partes = set()
    for cara in nombre.split(" // "):
        partes |= {cara, cara.split(",")[0], re.split(r",| the | of ", cara)[0], cara.split()[0]}
    partes = {p for p in partes if len(p) > 2}
    return "|".join(re.escape(p) for p in sorted(partes, key=len, reverse=True)) or re.escape(nombre)


def golpea(nombre, texto):
    """Gana algo al golpear él mismo y es difícil de parar, o premia que lo mejoren."""
    propio = _alias(nombre)
    if re.search(rf"cast a spell that targets (?:{propio})\b|\bexalted\b", texto, re.IGNORECASE):
        return True
    golpe = rf"whenever (?:{propio}|this creature) deals (?:combat )?damage to (?:a player|an opponent)" \
        r"|(?:^|\n|, )double strike\b"
    return bool(re.search(golpe, texto, re.IGNORECASE) and EVASION.search(texto))


def grande(texto, fuerza):
    """Grande y con evasión: se juega así aunque el texto no lo pida. Los dioses con devoción casi nunca atacan."""
    return (fuerza.isdecimal() and int(fuerza) >= FUERZA_GRANDE and "devotion" not in texto
            and bool(PROPIA.search(texto)))
