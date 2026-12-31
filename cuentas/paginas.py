import json

from allauth.core import ratelimit
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods

from . import guardado

TAMANO = 200_000  # lo más que ocupa de verdad son unos 70.000


@require_GET
@login_required
def mi_cuenta(request):
    return render(request, "cuentas/mi_cuenta.html")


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
        return JsonResponse(guardado.leer(usuario))
    if not ratelimit.consume(request, action="guardar", user=usuario):
        return _no(429)
    try:
        if int(request.headers.get("content-length") or 0) > TAMANO:
            return _no(400)
        datos = json.loads(request.body)
        if not isinstance(datos, dict):
            return _no(400)
        if datos.get("cuenta") != guardado.huella(usuario):
            return _no(409)  # ese navegador guardaba lo de otra cuenta
        if "suma" in datos:
            hecho = guardado.sumar(usuario, datos["suma"])
            return JsonResponse({**hecho, **guardado.leer(usuario)})
        return JsonResponse({"leer": guardado.cambiar(usuario, datos.get("cambios"))})
    except (ValueError, RecursionError, guardado.NoValido):
        return _no(400)
