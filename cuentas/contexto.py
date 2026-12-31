from django.conf import settings


def cuentas(request):
    return {"cuentas": settings.CUENTAS}
