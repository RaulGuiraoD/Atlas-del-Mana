from django.conf import settings
from django.db import DatabaseError

from .guardado import huella
from .models import Perfil


def cuentas(request):
    if not settings.CUENTAS:
        return {"cuentas": False}
    usuario = getattr(request, "user", None)
    datos = {"cuentas": True, "con_google": settings.GOOGLE, "de_quien": ""}
    if usuario and usuario.is_authenticated:
        datos["de_quien"] = huella(usuario)
        try:
            perfil = Perfil.objects.filter(usuario=usuario).first()
        except DatabaseError:  # la web se publica antes de crear la tabla
            perfil = None
        if perfil:
            datos |= {"apodo": perfil.apodo, "avatar": perfil.avatar}
    return datos
