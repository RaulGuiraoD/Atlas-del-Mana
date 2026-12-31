from django.conf import settings

from .guardado import huella


def cuentas(request):
    if not settings.CUENTAS:
        return {"cuentas": False}
    usuario = getattr(request, "user", None)
    return {"cuentas": True, "con_google": settings.GOOGLE, "de_quien": huella(usuario) if usuario and usuario.is_authenticated else ""}
