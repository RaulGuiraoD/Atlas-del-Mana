"""«Chrome en Windows», de lo que dice el navegador de sí mismo. Solo sale lo de estas listas."""

import re

NAVEGADORES = (("Edg", "Edge"), ("OPR|Opera", "Opera"), ("SamsungBrowser", "Samsung Internet"), ("Firefox|FxiOS", "Firefox"),
               ("Chrome|CriOS", "Chrome"), ("Safari", "Safari"))
SISTEMAS = (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"), ("Windows", "Windows"), ("Mac OS|Macintosh", "Mac"), ("Linux|X11", "Linux"))


def leer(request):
    """(navegador, sistema); vacío lo que no se reconoce."""
    texto = request.headers.get("user-agent", "")[:300]
    return tuple(next((nombre for patron, nombre in lista if re.search(patron, texto)), "") for lista in (NAVEGADORES, SISTEMAS))
