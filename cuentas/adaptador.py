"""Lo que se cambia de allauth."""

import logging
from base64 import urlsafe_b64encode
from secrets import randbelow, token_urlsafe
from smtplib import SMTPException
from urllib.parse import quote
from uuid import uuid4

from allauth.account.adapter import DefaultAccountAdapter
from allauth.account.auth_backends import AuthenticationBackend
from allauth.account.internal.stagekit import clear_login
from allauth.account.models import EmailAddress
from allauth.core import context as peticion
from allauth.core.exceptions import ImmediateHttpResponse
from allauth.mfa.adapter import DefaultMFAAdapter
from cryptography.fernet import Fernet
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.hashers import make_password
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import salted_hmac

from comandantes.idioma import raiz, t, t_luego
from comandantes.sugerencias import conexion

from .correos import AVISOS, CONFIRMAR, NORMALES, direccion, montar
from .limites import cabe_correo

registro = logging.getLogger(__name__)
CADUCADO = "account/messages/process_expired.txt"
DE_OTRA = "socialaccount/messages/account_connected_other.txt"


class Entrada(AuthenticationBackend):
    """Con cuentas se entra por correo; sin ellas, /admin sigue con su usuario."""

    def authenticate(self, request, **datos):
        if settings.CUENTAS:
            return super().authenticate(request, **datos)
        return ModelBackend.authenticate(self, request, **datos)


class Adaptador(DefaultAccountAdapter):
    error_messages = {
        **DefaultAccountAdapter.error_messages,
        "email_password_mismatch": t_luego("El correo o la contraseña no coinciden."),
        "incorrect_password": t_luego("La contraseña no es correcta."),
        "enter_current_password": t_luego("La contraseña no es correcta."),
        # Solo con el código bueno: quien lo tiene es el dueño de ese correo.
        "email_taken": t_luego("No se ha cambiado: ese correo ya es de otra cuenta."),
        "duplicate_email": t_luego("Ya es el correo de tu cuenta."),
        "incorrect_code": t_luego("El código no es correcto."),
        "too_many_login_attempts": t_luego("Demasiados intentos. Espera unos minutos y prueba otra vez."),
        "rate_limited": t_luego("Espera un minuto antes de pedir otro código."),
    }

    def get_reauthentication_methods(self, user):
        """El código por correo es solo para quien no tiene contraseña."""
        metodos = super().get_reauthentication_methods(user)
        return [m for m in metodos if m["id"] != "reauthenticate_by_code" or not user.has_usable_password()]

    def get_client_ip(self, request):
        """Una huella y no la IP: así los límites funcionan sin guardarla."""
        return salted_hmac("limites", f"{timezone.localdate()}|{conexion(request)}", algorithm="sha256").hexdigest()

    def is_open_for_signup(self, request):
        return settings.CUENTAS_REGISTRO

    def populate_username(self, request, user):
        """Al azar: de serie sale del correo."""
        user.username = uuid4().hex

    def generate_email_verification_code(self):
        return f"{randbelow(10 ** 6):06d}"

    generate_login_code = generate_email_verification_code

    def get_logout_redirect_url(self, request):
        return f"{raiz()}/"

    def get_password_change_redirect_url(self, request):
        return reverse("cuenta_acceso") + "#acceso"

    def get_email_verification_redirect_url(self, email_address):
        """Solo al cambiar el correo: al crear la cuenta se sigue entrando."""
        return self.get_password_change_redirect_url(peticion.request)

    def get_reset_password_from_key_url(self, key):
        return direccion("account_reset_password_from_key", uidb36="UID", key="KEY").replace("UID-KEY", quote(key))

    def add_message(self, request, level, message_template=None, message_context=None, extra_tags="", message=None):
        """Solo los fallos: lo que sale bien ya se ve en la página."""
        if level >= messages.ERROR:
            if message_template == CADUCADO:
                message = t("El código ha caducado. Pide otro.") if request.user.is_authenticated else t("El código ha caducado. Entra con tu correo y te enviaremos otro.")
            elif message_template == DE_OTRA:
                message = t("Esa cuenta de Google ya se usa en otra cuenta del Atlas.")
            messages.add_message(request, level, message or t("No se ha podido hacer. Inténtalo otra vez."))

    # Correos

    def send_mail(self, template_prefix, email, context):
        """Los de recuperar y los avisos fallan en silencio: decirlo descubriría quién tiene cuenta."""
        request = peticion.request
        normal = template_prefix in NORMALES
        fallo = None
        if not cabe_correo(email, reserva=not normal):
            fallo = t("Hoy ya hemos enviado todos los correos que podemos. Prueba mañana.")
        else:
            try:
                montar(template_prefix, email, {**context, "request": request}).send()
            except (SMTPException, OSError) as error:
                registro.error("Correo sin enviar: %s", type(error).__name__)
                fallo = t("Espera un minuto y prueba otra vez. No ha cambiado nada.") if request.user.is_authenticated else t("Espera un minuto y entra con tu correo y tu contraseña: te enviaremos otro código.")
        if fallo and (normal or template_prefix == CONFIRMAR):
            clear_login(request)
            aviso = {"titulo": t("No hemos podido enviar el correo"), "texto": fallo}
            raise ImmediateHttpResponse(render(request, "comandantes/aviso.html", aviso, status=503))

    def send_account_already_exists_mail(self, email):
        make_password(token_urlsafe())  # lo mismo que cuesta crear una cuenta
        self.send_mail("account/email/account_already_exists", email, {})

    def send_notification_mail(self, template_prefix, user, context=None, email=None):
        if template_prefix not in AVISOS:
            return
        context = context or {}
        # Si cambia el correo, se avisa al de antes y al nuevo.
        for uno in {email or EmailAddress.objects.get_primary_email(user), context.get("to_email")} - {None}:
            self.send_mail(template_prefix, uno, context)


class AdaptadorDosPasos(DefaultMFAAdapter):
    """Las claves de los dos pasos, cifradas con la de la web: la base de datos sola no basta para usarlas."""

    @staticmethod
    def _cifra():
        return Fernet(urlsafe_b64encode(salted_hmac("dos-pasos", "", algorithm="sha256").digest()))

    def encrypt(self, texto):
        return self._cifra().encrypt(texto.encode()).decode()

    def decrypt(self, cifrado):
        return self._cifra().decrypt(cifrado.encode()).decode()
