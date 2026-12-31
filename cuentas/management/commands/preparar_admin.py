from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Da por verificado el correo de quien administra, para que pueda entrar con las cuentas encendidas."

    def add_arguments(self, parser):
        parser.add_argument("--sin-dos-pasos", metavar="USUARIO", help="Quita sus dos pasos, si ha perdido el móvil y los códigos.")

    def handle(self, sin_dos_pasos=None, **opciones):
        if sin_dos_pasos:
            Authenticator.objects.filter(user__username=sin_dos_pasos, user__is_staff=True).delete()
            self.stdout.write("Dos pasos quitados: se piden otra vez al entrar.")
            return
        # Sin nombres ni correos: esto se ve en los registros de GitHub, que son públicos.
        listos = 0
        for usuario in User.objects.filter(is_staff=True, is_active=True):
            if not usuario.email:
                self.stdout.write("Hay un administrador sin correo: no podrá entrar con las cuentas encendidas.")
                continue
            EmailAddress.objects.update_or_create(user=usuario, email=usuario.email.lower(), defaults={"verified": True, "primary": True})
            listos += 1
        self.stdout.write(f"Administradores listos: {listos}")
