"""Topes de correos: los que caben al día en total y los que puede recibir cada persona."""

from django.conf import settings
from django.core.cache import cache
from django.db.models import F
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import CorreosDelDia

POR_PERSONA = 5


def queda(reserva=False):
    """Si hoy se puede enviar alguno más."""
    enviados = CorreosDelDia.objects.filter(dia=timezone.localdate()).values_list("cantidad", flat=True).first() or 0
    return enviados < _tope(reserva)


def _tope(reserva):
    return settings.CORREOS_AL_DIA - (0 if reserva else settings.CORREOS_RESERVADOS)


def cabe_correo(correo, reserva=False):
    """Apunta un correo y dice si puede salir. La reserva es para recuperar contraseñas y avisos."""
    dia = timezone.localdate()
    clave = f"correos:{salted_hmac('correos', f'{dia}|{correo.strip().lower()}', algorithm='sha256').hexdigest()}"
    suyos = cache.get(clave, 0)
    if suyos >= POR_PERSONA:
        return False
    CorreosDelDia.objects.get_or_create(dia=dia)
    # Sumar y comprobar a la vez: dos peticiones juntas no se cuelan.
    if not CorreosDelDia.objects.filter(dia=dia, cantidad__lt=_tope(reserva)).update(cantidad=F("cantidad") + 1):
        return False
    cache.set(clave, suyos + 1, 24 * 60 * 60)
    return True
