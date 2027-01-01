"""Solo las páginas que se usan, no todas las de allauth. Los nombres son los que él espera."""

from functools import wraps

from allauth.account import views as cuenta
from allauth.account.internal.flows.email_verification_by_code import EMAIL_VERIFICATION_CODE_SESSION_KEY as PENDIENTE
from allauth.account.internal.stagekit import clear_login
from allauth.mfa.base import views as dos_pasos
from allauth.mfa.recovery_codes import views as codigos
from allauth.mfa.totp import views as movil
from django.conf import settings
from django.http import Http404
from django.shortcuts import redirect
from django.urls import path, re_path
from django.views.decorators.cache import never_cache
from django.views.decorators.csp import csp_override
from django.views.decorators.http import require_POST
from django.views.generic import RedirectView

from . import google, paginas
from .formularios import CodigoConfirmar, PedirCodigo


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


def _de_google(vista):
    @wraps(vista)
    def si_hay_claves(request, *args, **kwargs):
        if not settings.GOOGLE:
            raise Http404
        return vista(request, *args, **kwargs)
    return _pagina(si_hay_claves)


def _con_boton(vista):
    """Las páginas con botón de Google dejan que un formulario acabe allí; las demás, no."""
    abierta = csp_override({**settings.SECURE_CSP, "form-action": [*settings.SECURE_CSP["form-action"], "https://accounts.google.com"]})(vista)

    @wraps(vista)
    def con_boton(request, *args, **kwargs):
        return (abierta if settings.GOOGLE else vista)(request, *args, **kwargs)
    return con_boton


def _entrada(vista):
    """Con un código a medias se vuelve a él, exista o no la cuenta: allauth solo lo hace si existe, y así se sabría."""
    @wraps(vista)
    def con_codigo(request, *args, **kwargs):
        request.session.pop("socialaccount_sociallogin", None)  # un alta de Google sin terminar
        if PENDIENTE in request.session:
            if request.method == "GET" and "empezar" not in request.GET:
                return redirect("account_email_verification_sent")
            del request.session[PENDIENTE]
            clear_login(request)
        return vista(request, *args, **kwargs)
    return _pagina(con_codigo)


urlpatterns = [
    path("cuenta", _con_boton(_pagina(paginas.mi_cuenta)), name="account_email"),
    path("cuenta/perfil", _pagina(paginas.guardar_perfil), name="cuenta_perfil"),
    path("cuenta/tuyo", _con_boton(_pagina(paginas.tuyo)), name="cuenta_guardado"),
    path("cuenta/acceso", _con_boton(_pagina(paginas.acceso)), name="cuenta_acceso"),
    path("cuenta/sesiones", _con_boton(_pagina(paginas.sesiones_abiertas)), name="cuenta_sesiones"),
    path("cuenta/datos", _con_boton(_pagina(paginas.tus_datos)), name="cuenta_datos"),
    path("cuenta/contrasena", _pagina(cuenta.password_change), name="account_change_password"),
    path("cuenta/contrasena/poner", _pagina(cuenta.password_set), name="account_set_password"),
    path("cuenta/correo", _pagina(paginas.correo), name="cuenta_correo"),
    path("cuenta/sesiones/cerrar", _pagina(paginas.cerrar_sesiones), name="cuenta_cerrar_sesiones"),
    path("cuenta/artes/quitar", _pagina(paginas.quitar_artes), name="cuenta_quitar_artes"),
    path("cuenta/descargar", _pagina(paginas.descargar), name="cuenta_descargar"),
    path("cuenta/borrar", _pagina(paginas.borrar), name="cuenta_borrar"),
    path("cuenta/borrada", _pagina(paginas.borrada), name="cuenta_borrada"),
    path("cuenta/guardado", _pagina(paginas.lo_guardado)),
    path("cuenta/entrar", _con_boton(_entrada(cuenta.login)), name="account_login"),
    path("cuenta/crear", _con_boton(_entrada(cuenta.signup)), name="account_signup"),
    path("cuenta/verificar", _pagina(cuenta.email_verification_sent), name="account_email_verification_sent"),
    path("cuenta/recuperar", _pagina(cuenta.password_reset), name="account_reset_password"),
    path("cuenta/recuperar/enviado", _pagina(cuenta.password_reset_done), name="account_reset_password_done"),
    re_path(r"^cuenta/nueva/(?P<uidb36>[0-9A-Za-z]+)-(?P<key>[\w-]+)$", _pagina(cuenta.password_reset_from_key), name="account_reset_password_from_key"),
    path("cuenta/salir", _pagina(require_POST(cuenta.logout)), name="account_logout"),
    path("cuenta/confirmar", _pagina(cuenta.reauthenticate), name="account_reauthenticate"),
    path("cuenta/confirmar/codigo", _pagina(cuenta.RequestReauthenticationCodeView.as_view(form_class=PedirCodigo)), name="account_request_reauthentication_code"),
    path("cuenta/confirmar/codigo/escribir", _pagina(cuenta.ConfirmReauthenticationCodeView.as_view(form_class=CodigoConfirmar)), name="account_confirm_reauthentication_code"),
    path("cuenta/google", _de_google(_entrada(paginas.ir_a_google)), name="google_login"),
    path("cuenta/google/vuelta", _de_google(google.vuelta), name="google_callback"),
    path("cuenta/google/crear", _de_google(google.alta), name="socialaccount_signup"),
    path("cuenta/google/quitar", _pagina(paginas.quitar_google), name="cuenta_quitar_google"),
    path("cuenta/cerrada", _pagina(cuenta.account_inactive), name="account_inactive"),
    path("cuenta/dos-pasos", _pagina(dos_pasos.authenticate), name="mfa_authenticate"),
    path("cuenta/dos-pasos/activar", _de_admin(movil.activate_totp), name="mfa_activate_totp"),
    path("cuenta/dos-pasos/confirmar", _de_admin(dos_pasos.reauthenticate), name="mfa_reauthenticate"),
    path("cuenta/dos-pasos/codigos", _de_admin(codigos.view_recovery_codes), name="mfa_view_recovery_codes"),
    path("cuenta/dos-pasos/codigos/nuevos", _de_admin(codigos.generate_recovery_codes), name="mfa_generate_recovery_codes"),
    # allauth vuelve aquí al terminar. Los dos pasos no se quitan: son obligatorios.
    path("cuenta/dos-pasos/listo", _de_admin(RedirectView.as_view(pattern_name="admin:index")), name="mfa_index"),
    path("cuenta/dos-pasos/quitar", _de_admin(RedirectView.as_view(pattern_name="admin:index")), name="mfa_deactivate_totp"),
]
