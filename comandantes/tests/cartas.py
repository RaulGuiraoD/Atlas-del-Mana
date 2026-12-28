"""Cartas de ejemplo con el mismo formato que Scryfall (textos abreviados)."""


def carta(nombre, **extra):
    datos = {
        "oracle_id": f"id-{nombre}",
        "name": nombre,
        "type_line": "Legendary Creature — Human",
        "oracle_text": "",
        "color_identity": ["G"],
        "cmc": 3.0,
        "legalities": {"commander": "legal"},
        "games": ["paper"],
        "rarity": "rare",
        "set": "tst",
        "released_at": "2020-01-01",
        "scryfall_uri": "https://scryfall.com/card/tst/1",
        "image_uris": {"normal": "https://cards.scryfall.io/x.jpg"},
    }
    datos.update(extra)
    return datos
