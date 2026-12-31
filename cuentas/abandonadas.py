"""Las cuentas que se borran solas: sin verificar en 7 días o sin usar en 24 meses. Estas, con aviso 30 días antes."""

from datetime import timedelta
from smtplib import SMTPException, SMTPRecipientsRefused

from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth.models import User
from django.db.models import Exists, F, OuterRef, Q
from django.utils import timezone

from .correos import montar
from .limites import cabe_correo
from .models import Preferencias

DIAS_SIN_VERIFICAR = 7
MESES_SIN_USO = 24
DIAS_DE_AVISO = 30
AVISOS_POR_NOCHE = 20  # el resto de los correos del día, para quien los necesite

# La de administración no se borra nunca.
PERSONAS = User.objects.filter(is_staff=False, is_superuser=False)


class SinAvisar(Exception):
    """Queda gente por avisar y no salen los correos."""


def _borrar(usuarios):
    _, borradas = usuarios.delete()
    return borradas.get("auth.User", 0)


def borrar_sin_verificar():
    verificado = EmailAddress.objects.filter(user=OuterRef("pk"), verified=True)
    return _borrar(PERSONAS.filter(~Exists(verificado), date_joined__lt=timezone.now() - timedelta(days=DIAS_SIN_VERIFICAR)))


def _sin_uso():
    limite = timezone.localdate() - timedelta(days=MESES_SIN_USO * 30.5)
    return PERSONAS.filter(preferencias__ultimo_uso__lt=limite)


def borrar_avisadas():
    """Un aviso anterior al último uso ya no cuenta: volvió después."""
    hasta = timezone.localdate() - timedelta(days=DIAS_DE_AVISO)
    return _borrar(_sin_uso().filter(preferencias__aviso_borrado__gt=F("preferencias__ultimo_uso"), preferencias__aviso_borrado__lte=hasta))


def avisar():
    hoy, avisadas = timezone.localdate(), 0
    sin_aviso = Q(preferencias__aviso_borrado=None) | Q(preferencias__aviso_borrado__lte=F("preferencias__ultimo_uso"))
    for usuario in _sin_uso().filter(sin_aviso).order_by("preferencias__ultimo_uso")[:AVISOS_POR_NOCHE]:
        if not settings.CORREO_USUARIO:
            raise SinAvisar("faltan CORREO_USUARIO y CORREO_CLAVE")
        if not cabe_correo(usuario.email):
            break
        try:
            montar("cuentas/sin_uso", usuario.email, {"dia": hoy + timedelta(days=DIAS_DE_AVISO)}).send()
        except SMTPRecipientsRefused:
            pass  # ese correo ya no existe: no hay a quién avisar
        except (SMTPException, OSError) as error:
            raise SinAvisar(type(error).__name__) from None
        Preferencias.objects.filter(usuario=usuario).update(aviso_borrado=hoy)
        avisadas += 1
    return avisadas
