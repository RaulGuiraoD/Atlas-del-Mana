"""Privacidad, cookies y condiciones. Cada texto, entero en su idioma, en templates/comandantes/legal."""

from django.shortcuts import render
from django.views.decorators.http import require_GET
from rest_framework.throttling import AnonRateThrottle

from .idioma import actual
from .paginas import _demasiadas

# El correo público del proyecto. Mientras esté vacío, se escribe por GitHub.
CONTACTO = ""
REPOSITORIO = "https://github.com/RaulGuiraoD/Atlas-del-Mana"
APARTADOS = {
    "privacidad": ("Privacidad", "Qué datos guarda El Atlas del Maná, para qué, cuánto tiempo y cómo pedir que se borren."),
    "cookies": ("Cookies", "Qué guarda El Atlas del Maná en tu navegador y cómo elegir lo que recuerda."),
    "condiciones": ("Condiciones", "Las reglas de uso de El Atlas del Maná, una web gratuita de aficionados a Magic."),
}


@require_GET
def pagina(request, apartado):
    if not AnonRateThrottle().allow_request(request, None):
        return _demasiadas(request)
    titulo, descripcion = APARTADOS[apartado]
    contexto = {
        "apartado": apartado, "titulo": titulo, "descripcion": descripcion, "contacto": CONTACTO, "repositorio": REPOSITORIO,
        "texto": f"comandantes/legal/{apartado}.{actual()}.html",
    }
    return render(request, "comandantes/legal/pagina.html", contexto)
