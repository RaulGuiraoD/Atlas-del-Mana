"""Las sesiones abiertas de cada cuenta: apuntarlas, enseñarlas y cerrarlas. Sin IP."""

from datetime import timedelta

from allauth.account import signals
from django.contrib.sessions.models import Session
from django.dispatch import receiver
from django.utils import timezone

from comandantes.idioma import t

from .fechas import hace
from .models import Preferencias, Sesion
from .navegador import leer

NUESTRA = "atlas-sesion"  # la clave de la sesión cambia al poner otra contraseña; la fila no
CADA = timedelta(minutes=5)


def apuntar(request):
    """Que la sesión con la que se mira esté en la lista, y con qué fecha."""
    sesion, ahora = request.session, timezone.now()
    if not sesion.session_key:
        sesion.save()
    fila = Sesion.objects.filter(usuario=request.user, pk=sesion.get(NUESTRA)).first()
    if not fila:
        fila, _ = Sesion.objects.update_or_create(clave=sesion.session_key, defaults={"usuario": request.user, "navegador": "|".join(leer(request))})
        sesion[NUESTRA] = fila.pk
    elif fila.clave != sesion.session_key or ahora - fila.ultimo_uso > CADA:
        fila.clave, fila.ultimo_uso = sesion.session_key, ahora
        fila.save(update_fields=["clave", "ultimo_uso"])
    return fila


def nombre(fila):
    navegador, _, sistema = fila.navegador.partition("|")
    if navegador and sistema:
        return t("{navegador} en {sistema}", navegador=navegador, sistema=sistema)
    return navegador or sistema or t("Navegador desconocido")


def abiertas(request):
    esta = apuntar(request)
    vivas = Session.objects.filter(expire_date__gt=timezone.now()).values("session_key")
    filas = Sesion.objects.filter(usuario=request.user, clave__in=vivas)
    lista = [{"id": f.pk, "nombre": nombre(f), "esta": f.pk == esta.pk, "cuando": hace(f.ultimo_uso)} for f in filas]
    return sorted(lista, key=lambda s: not s["esta"])


def cerrar(filas):
    Session.objects.filter(session_key__in=list(filas.values_list("clave", flat=True))).delete()
    filas.delete()


def cerrar_una(request, pk):
    cerrar(Sesion.objects.filter(usuario=request.user, pk=pk))


def cerrar_otras(request):
    cerrar(Sesion.objects.filter(usuario=request.user).exclude(pk=apuntar(request).pk))


# Con las cuentas apagadas no salta ninguna: son de allauth, no de Django.

@receiver(signals.user_logged_in)
def al_entrar(request, user, **resto):
    apuntar(request)
    Preferencias.objects.update_or_create(usuario=user, defaults={"ultimo_uso": timezone.localdate()})


@receiver(signals.password_changed)
@receiver(signals.password_set)
def al_cambiar_la_contrasena(request, user, **resto):
    _apuntar_cambio(user)
    cerrar_otras(request)


@receiver(signals.password_reset)
def al_recuperarla(request, user, **resto):
    """Todavía no se ha entrado: se cierran todas."""
    _apuntar_cambio(user)
    cerrar(Sesion.objects.filter(usuario=user))


@receiver(signals.user_logged_out)
def al_salir(request, user, **resto):
    # Esta también salta al salir de /admin: sin cuentas no hay nada apuntado.
    fila = request.session.get(NUESTRA)
    if fila and user:
        Sesion.objects.filter(usuario=user, pk=fila).delete()


def _apuntar_cambio(usuario):
    Preferencias.objects.update_or_create(usuario=usuario, defaults={"contrasena_cambiada": timezone.localdate()})
