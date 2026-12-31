from allauth.account.models import EmailAddress
from allauth.mfa.totp.internal import auth
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings

from comandantes.memoria import cache as memoria

CLAVE = "una frase larga de prueba"


@override_settings(CUENTAS=True)
class ConCuentas(TestCase):
    def setUp(self):
        cache.clear()
        memoria.clear()

    def crear(self, correo="ana@ejemplo.com", verificado=True, **campos):
        usuario = User.objects.create_user(correo.replace("@", "-"), correo, CLAVE, **campos)
        EmailAddress.objects.create(user=usuario, email=correo, verified=verificado, primary=True)
        return usuario

    def admin(self):
        return self.crear("raul@ejemplo.com", is_staff=True, is_superuser=True)

    def entrar(self, correo="ana@ejemplo.com", clave=CLAVE, siguiente="", ip="81.0.0.1"):
        return self.client.post("/cuenta/entrar", {"login": correo, "password": clave, "next": siguiente}, headers={"x-forwarded-for": ip})


def poner_dos_pasos(usuario):
    secreto = auth.generate_totp_secret()
    auth.TOTP.activate(usuario, secreto)
    return secreto


def codigo(secreto, n=1):
    """Hay tres válidos a la vez y cada uno sirve una sola vez."""
    return auth.format_hotp_value(auth.hotp_value(secreto, list(auth.yield_hotp_counters_from_time())[n]))
