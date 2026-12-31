"""/admin con dos pasos obligatorios. Con las cuentas apagadas, el de siempre."""

from allauth.account.internal.flows.login import get_authentication_records
from allauth.mfa.models import Authenticator
from allauth.mfa.utils import is_mfa_enabled
from allauth.socialaccount.models import SocialAccount, SocialApp, SocialToken
from django.conf import settings
from django.contrib.admin import AdminSite
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme, urlencode

OCULTOS = {Authenticator, SocialAccount, SocialApp, SocialToken}  # sus claves no se enseñan


def paso_los_dos(request):
    """En esta misma sesión: una abierta antes de ponerlos no vale."""
    return any(r.get("method") == "mfa" for r in get_authentication_records(request, request.user))


class Administracion(AdminSite):
    def register(self, modelos, admin_class=None, **opciones):
        if OCULTOS.isdisjoint(modelos if isinstance(modelos, (list, tuple)) else [modelos]):
            super().register(modelos, admin_class, **opciones)

    def has_permission(self, request):
        return super().has_permission(request) and (not settings.CUENTAS or paso_los_dos(request))

    def login(self, request, extra_context=None):
        if not settings.CUENTAS or self.has_permission(request):
            return super().login(request, extra_context)
        siguiente = request.GET.get("next", "")
        if not url_has_allowed_host_and_scheme(siguiente, {request.get_host()}, request.is_secure()):
            siguiente = reverse("admin:index")
        if not request.user.is_authenticated:
            nombre = "account_login"
        elif not super().has_permission(request):
            raise PermissionDenied
        elif is_mfa_enabled(request.user, [Authenticator.Type.TOTP]):
            nombre = "mfa_reauthenticate"
        else:
            return redirect("mfa_activate_totp")
        return redirect(f"{reverse(nombre)}?{urlencode({'next': siguiente})}")
