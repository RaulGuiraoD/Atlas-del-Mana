"""Reglas de Commander sobre una carta con el formato de Scryfall."""

import re

ORDEN_COLORES = "WUBRG"


def frontal(carta):
    caras = carta.get("card_faces")
    return caras[0] if caras else carta


def texto(carta):
    caras = carta.get("card_faces") or [carta]
    return "\n".join(c.get("oracle_text", "") for c in caras)


def identidad(colores):
    return "".join(c for c in ORDEN_COLORES if c in colores)


def es_trasfondo(carta):
    tipo = frontal(carta).get("type_line", "")
    return "Legendary" in tipo and "Background" in tipo


def es_comandante(carta):
    if carta.get("legalities", {}).get("commander") not in ("legal", "banned"):
        return False
    # Las cartas fusionadas no pueden ser comandante.
    if any(p["component"] == "meld_result" and p["name"] == carta["name"] for p in carta.get("all_parts", [])):
        return False
    cara = frontal(carta)
    tipo = cara.get("type_line", "")
    contenido = texto(carta)
    if "can be your commander" in contenido:
        return True
    # Grist y similares: criatura en cualquier zona salvo el campo de batalla.
    if re.search(r"isn't on the battlefield, it's a .* creature", contenido):
        return True
    if "Legendary" not in tipo:
        return False
    if "Creature" in tipo or "Vehicle" in tipo:
        return True
    return "Spacecraft" in tipo and "power" in {**carta, **cara}


def tipo_pareja(carta):
    """Devuelve (tipo, detalle)."""
    for linea in texto(carta).split("\n"):
        if m := re.match(r"Partner with ([^(]+)", linea):
            return "partner_con", m[1].strip()
        if m := re.match(r"Partner—([^(]+)", linea):
            return "partner_grupo", m[1].strip()
        if re.match(r"Partner(?: \(|$)", linea):
            return "partner", ""
        if linea.startswith("Friends forever"):
            return "partner_grupo", "Friends forever"
        if linea.startswith("Choose a Background"):
            return "trasfondo", ""
        if linea.startswith("Doctor's companion"):
            return "doctor", ""
    return "", ""


def es_doctor(carta):
    tipo = frontal(carta).get("type_line", "")
    supertipos, _, subtipos = tipo.partition(" — ")
    return "Legendary" in supertipos and subtipos == "Time Lord Doctor"
