"""Llevarse los datos y borrar la cuenta."""

from allauth.account.adapter import get_adapter
from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount
from django.contrib.auth import get_user_model, logout
from django.db import transaction
from django.utils import timezone

from comandantes.models import Arte

from . import guardado, perfil, sesiones
from .models import ArteElegido, Favorito, Preferencias, Sesion


def _fecha(momento):
    return timezone.localtime(momento).isoformat(timespec="seconds") if momento else None


def todo(usuario):
    """Lo que hay de alguien, menos lo que serviría para entrar en su cuenta."""
    preferencias = Preferencias.objects.filter(usuario=usuario).first() or Preferencias()
    elegidos = ArteElegido.objects.filter(usuario=usuario).select_related("carta")
    suyo = perfil.de(usuario)
    artes = {(a.carta_id, a.ilustracion): a.imagen for a in Arte.objects.filter(carta__in=[e.carta_id for e in elegidos])}
    return {
        "web": "El Atlas del Maná",
        "descargado": _fecha(timezone.now()),
        "apodo": suyo.apodo or None,
        "avatar": suyo.avatar or None,
        "correo": usuario.email,
        "correo_verificado": EmailAddress.objects.filter(user=usuario, email=usuario.email, verified=True).exists(),
        "alta": _fecha(usuario.date_joined),
        "ultima_entrada": _fecha(usuario.last_login),
        "ultimo_uso": preferencias.ultimo_uso and str(preferencias.ultimo_uso),
        "contrasena_cambiada": preferencias.contrasena_cambiada and str(preferencias.contrasena_cambiada),
        "aviso_de_borrado": preferencias.aviso_borrado and str(preferencias.aviso_borrado),
        "condiciones_aceptadas": [{"version": a.version, "fecha": _fecha(a.fecha)} for a in usuario.aceptaciones.order_by("fecha")],
        "google": [
            {"numero": g.uid, "correo": g.extra_data.get("email"), "conectada": _fecha(g.date_joined), "ultima_entrada": _fecha(g.last_login)}
            for g in SocialAccount.objects.filter(user=usuario)
        ],
        "grimorio": guardado.NOMBRES.get(preferencias.grimorio),
        "fondo_en_movimiento": not preferencias.fondo_quieto,
        "favoritos": [
            {"cartas": [c.nombre_en for c in (f.carta, f.segunda) if c], "fecha": _fecha(f.fecha)}
            for f in Favorito.objects.filter(usuario=usuario).select_related("carta", "segunda")
        ],
        "artes": [{"carta": e.carta.nombre_en, "ilustracion": e.arte, "imagen": artes.get((e.carta_id, e.arte))} for e in elegidos],
        "sesiones": [
            {"navegador": sesiones.nombre(s), "abierta": _fecha(s.abierta), "ultimo_uso": _fecha(s.ultimo_uso)}
            for s in Sesion.objects.filter(usuario=usuario)
        ],
    }


def borrar(request):
    """Todo cuelga del usuario, así que se va con él. El aviso sale después: si falla, da igual."""
    usuario = get_user_model().objects.get(pk=request.user.pk)
    correo = usuario.email
    with transaction.atomic():
        sesiones.cerrar(Sesion.objects.filter(usuario=usuario))
        logout(request)
        usuario.delete()
    get_adapter().send_mail("cuentas/borrada", correo, {})
