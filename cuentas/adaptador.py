"""Lo que se cambia de allauth."""

from base64 import urlsafe_b64encode

from allauth.account.adapter import DefaultAccountAdapter
from allauth.account.auth_backends import AuthenticationBackend
from allauth.mfa.adapter import DefaultMFAAdapter
from cryptography.fernet import Fernet
from django.conf import settings
from django.contrib.auth.backends import ModelBackend
from django.utils import timezone
from django.utils.crypto import salted_hmac

from comandantes.sugerencias import conexion


class Entrada(AuthenticationBackend):
    """Con cuentas se entra por correo; sin ellas, /admin sigue con su usuario."""

    def authenticate(self, request, **datos):
        if settings.CUENTAS:
            return super().authenticate(request, **datos)
        return ModelBackend.authenticate(self, request, **datos)


class Adaptador(DefaultAccountAdapter):
    def get_client_ip(self, request):
        """Una huella y no la IP: así los límites funcionan sin guardarla."""
        return salted_hmac("limites", f"{timezone.localdate()}|{conexion(request)}", algorithm="sha256").hexdigest()

    def is_open_for_signup(self, request):
        return settings.CUENTAS_REGISTRO


class AdaptadorDosPasos(DefaultMFAAdapter):
    """Las claves de los dos pasos, cifradas con la de la web: la base de datos sola no basta para usarlas."""

    @staticmethod
    def _cifra():
        return Fernet(urlsafe_b64encode(salted_hmac("dos-pasos", "", algorithm="sha256").digest()))

    def encrypt(self, texto):
        return self._cifra().encrypt(texto.encode()).decode()

    def decrypt(self, cifrado):
        return self._cifra().decrypt(cifrado.encode()).decode()
