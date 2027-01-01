"""Mi cuenta, y lo que los scripts leen y guardan en ella."""

import json

from allauth.account.adapter import get_adapter
from allauth.account.decorators import reauthentication_required
from allauth.account.internal.flows.reauthentication import did_recently_reauthenticate
from allauth.core import ratelimit
from allauth.socialaccount.adapter import get_adapter as get_google
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import urlencode
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from comandantes.idioma import t

from . import datos, guardado, perfil, sesiones
from .fechas import dia, hace
from .formularios import Borrar, OtroCorreo
from .google import conectada
from .models import ArteElegido, Favorito, Preferencias

TAMANO = 200_000  # lo más que ocupa de verdad son unos 70.000


def _mia(request, parte, form_perfil=None):
    """Las cinco partes van siempre: en el móvil se ven seguidas y en el ordenador, la elegida."""
    usuario = request.user
    preferencias = Preferencias.objects.filter(usuario=usuario).first() or Preferencias()
    cambiada = preferencias.contrasena_cambiada
    if not usuario.has_usable_password():
        contrasena = t("Sin poner: entras con Google")
    else:
        contrasena = t("Cambiada {cuando}", cuando=hace(cambiada)) if cambiada else t("Puesta el {dia}", dia=dia(usuario.date_joined))
    abiertas, suyo = sesiones.abiertas(request), perfil.de(usuario)
    return render(request, "cuentas/mi_cuenta.html", {
        "parte": parte,
        "form_perfil": form_perfil or perfil.Formulario(initial={"apodo": suyo.apodo, "avatar": suyo.avatar}),
        "avatares": perfil.AVATARES, "largo_apodo": perfil.LARGO, "listo": "listo" in request.GET,
        "favoritos": Favorito.objects.filter(usuario=usuario).count(),
        "artes": ArteElegido.objects.filter(usuario=usuario).count(),
        "grimorio": guardado.NOMBRES.get(preferencias.grimorio, "Atlas"),
        "quieto": preferencias.fondo_quieto,
        "contrasena": contrasena, "google": conectada(usuario),
        "sesiones": abiertas, "hay_otras": len(abiertas) > 1,
        "confirmado": "confirmado" in request.GET and did_recently_reauthenticate(request),
        "form": Borrar(user=usuario),
    })


@require_GET
@login_required
def mi_cuenta(request):
    return _mia(request, "perfil")


@require_GET
@login_required
def tuyo(request):
    return _mia(request, "guardado")


@require_GET
@login_required
def acceso(request):
    return _mia(request, "acceso")


@require_GET
@login_required
def sesiones_abiertas(request):
    return _mia(request, "sesiones")


@require_GET
@login_required
def tus_datos(request):
    return _mia(request, "datos")


@require_POST
@login_required
def guardar_perfil(request):
    if espera := ratelimit.consume_or_429(request, action="guardar", user=request.user):
        return espera
    form = perfil.Formulario(request.POST)
    if not form.is_valid():
        return _mia(request, "perfil", form)
    perfil.guardar(request.user, form.cleaned_data)
    return redirect(f"{reverse('account_email')}?listo=1#perfil")


def _volver(parte):
    return redirect(f"{reverse(f'cuenta_{parte}')}#{parte}")


@require_http_methods(["GET", "POST"])
@login_required
@reauthentication_required
def correo(request):
    if request.method == "POST" and (espera := ratelimit.consume_or_429(request, action="manage_email", user=request.user)):
        return espera
    form = OtroCorreo(data=request.POST or None, user=request.user)
    if form.is_valid():
        form.save(request)  # no cambia hasta escribir el código
        return redirect("account_email_verification_sent")
    return render(request, "cuentas/correo_nuevo.html", {"form": form})


def _a_confirmar(vuelta):
    return redirect(f"{reverse('account_reauthenticate')}?{urlencode({'next': vuelta})}")


@require_POST
def ir_a_google(request):
    """Sin sesión, para entrar; con ella, para conectarla a la cuenta."""
    if espera := ratelimit.consume_or_429(request, action="google"):
        return espera
    dentro = request.user.is_authenticated
    if dentro and conectada(request.user):
        return _volver("acceso")
    if dentro and not did_recently_reauthenticate(request):
        return _a_confirmar(reverse("cuenta_acceso") + "?confirmado=1")
    siguiente = request.POST.get("next", "")
    return get_google().get_provider(request, "google").redirect(
        request, process="connect" if dentro else "login",
        next_url=siguiente if not dentro and siguiente and get_adapter().is_safe_url(siguiente) else None,
        recordar="remember" in request.POST,
    )


@require_POST
@login_required
@reauthentication_required
def quitar_google(request):
    cuenta = conectada(request.user)
    if cuenta and request.user.has_usable_password():  # sin ella no podría volver a entrar
        cuenta.delete()
        get_adapter().send_notification_mail("socialaccount/email/account_disconnected", request.user)
    return _volver("acceso")


@require_POST
@login_required
def cerrar_sesiones(request):
    cual = request.POST.get("sesion", "")
    if cual == "otras":
        sesiones.cerrar_otras(request)
    elif cual.isascii() and cual.isdigit() and len(cual) < 19:
        sesiones.cerrar_una(request, int(cual))
    return _volver("sesiones")


@require_POST
@login_required
def quitar_artes(request):
    ArteElegido.objects.filter(usuario=request.user).delete()
    return _volver("guardado")


@require_POST
@login_required
def descargar(request):
    if not did_recently_reauthenticate(request):
        return _a_confirmar(reverse("cuenta_datos") + "?confirmado=1")
    if espera := ratelimit.consume_or_429(request, action="descargar", user=request.user):
        return espera
    respuesta = JsonResponse(datos.todo(request.user), json_dumps_params={"ensure_ascii": False, "indent": 2})
    respuesta["Content-Disposition"] = 'attachment; filename="atlas-del-mana-mis-datos.json"'
    return respuesta


@sensitive_post_parameters("password")
@require_http_methods(["GET", "POST"])
@login_required
def borrar(request):
    if request.user.is_staff:  # sin ella no se podría entrar en /admin
        return _volver("datos")
    if not request.user.has_usable_password() and not did_recently_reauthenticate(request):
        return _a_confirmar(reverse("cuenta_borrar"))
    if request.method == "POST" and (espera := ratelimit.consume_or_429(request, action="reauthenticate", user=request.user)):
        return espera
    form = Borrar(request.POST if request.method == "POST" else None, user=request.user)
    if form.is_valid():
        datos.borrar(request)
        return redirect(reverse("cuenta_borrada") + ("?copia=1" if form.cleaned_data["copia"] else ""))
    return render(request, "cuentas/borrar.html", {"form": form})


@require_GET
def borrada(request):
    if request.user.is_authenticated:
        return redirect("account_email")
    return render(request, "cuentas/borrada.html", {"copia": "copia" in request.GET})


def _no(estado):
    return JsonResponse({}, status=estado)


@ensure_csrf_cookie
@require_http_methods(["GET", "POST"])
def lo_guardado(request):
    """Lo leen y lo cambian los scripts (guardado.js)."""
    usuario = request.user
    if not usuario.is_authenticated:
        return _no(401)
    if request.method == "GET":
        sesiones.apuntar(request)
        return JsonResponse(guardado.leer(usuario))
    if not ratelimit.consume(request, action="guardar", user=usuario):
        return _no(429)
    try:
        if int(request.headers.get("content-length") or 0) > TAMANO:
            return _no(400)
        llega = json.loads(request.body)
        if not isinstance(llega, dict):
            return _no(400)
        if llega.get("cuenta") != guardado.huella(usuario):
            return _no(409)  # ese navegador guardaba lo de otra cuenta
        if "suma" in llega:
            hecho = guardado.sumar(usuario, llega["suma"])
            return JsonResponse({**hecho, **guardado.leer(usuario)})
        return JsonResponse({"leer": guardado.cambiar(usuario, llega.get("cambios"))})
    except (ValueError, RecursionError, guardado.NoValido):
        return _no(400)
