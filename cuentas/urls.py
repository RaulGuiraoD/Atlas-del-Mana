"""Solo las páginas que se usan, no todas las de allauth. Los nombres son los que él espera."""

from functools import wraps

from allauth.account import views as cuenta
from allauth.mfa.base import views as dos_pasos
from allauth.mfa.recovery_codes import views as codigos
from allauth.mfa.totp import views as movil
from django.conf import settings
from django.http import Http404
from django.urls import path
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from django.views.generic import RedirectView


def _pagina(vista, solo_admin=False):
    @never_cache
    @wraps(vista)
    def con_permiso(request, *args, **kwargs):
        # Apagadas, ni se mira la sesión: las tablas pueden no estar todavía.
        if not settings.CUENTAS or (solo_admin and not request.user.is_staff):
            raise Http404
        return vista(request, *args, **kwargs)
    return con_permiso


def _de_admin(vista):
    return _pagina(vista, solo_admin=True)


urlpatterns = [
    path("entrar", _pagina(cuenta.login), name="account_login"),
    path("salir", _pagina(require_POST(cuenta.logout)), name="account_logout"),
    path("confirmar", _pagina(cuenta.reauthenticate), name="account_reauthenticate"),
    path("cerrada", _pagina(cuenta.account_inactive), name="account_inactive"),
    path("dos-pasos", _pagina(dos_pasos.authenticate), name="mfa_authenticate"),
    path("dos-pasos/activar", _de_admin(movil.activate_totp), name="mfa_activate_totp"),
    path("dos-pasos/confirmar", _de_admin(dos_pasos.reauthenticate), name="mfa_reauthenticate"),
    path("dos-pasos/codigos", _de_admin(codigos.view_recovery_codes), name="mfa_view_recovery_codes"),
    path("dos-pasos/codigos/nuevos", _de_admin(codigos.generate_recovery_codes), name="mfa_generate_recovery_codes"),
    # allauth vuelve aquí al terminar. Los dos pasos no se quitan: son obligatorios.
    path("dos-pasos/listo", _de_admin(RedirectView.as_view(pattern_name="admin:index")), name="mfa_index"),
    path("dos-pasos/quitar", _de_admin(RedirectView.as_view(pattern_name="admin:index")), name="mfa_deactivate_totp"),
]
