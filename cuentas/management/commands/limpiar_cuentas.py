from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from cuentas import abandonadas
from cuentas.models import Contador, CorreosDelDia, Sesion


class Command(BaseCommand):
    help = "Borra las cuentas sin verificar o sin uso (a estas las avisa antes), las sesiones caducadas y los contadores viejos."

    def handle(self, **opciones):
        ahora = timezone.now()
        # Solo cifras: los registros de GitHub son públicos.
        self.stdout.write(f"Cuentas sin verificar borradas: {abandonadas.borrar_sin_verificar()}")
        self.stdout.write(f"Cuentas sin uso borradas: {abandonadas.borrar_avisadas()}")
        Session.objects.filter(expire_date__lt=ahora).delete()
        Sesion.objects.exclude(clave__in=Session.objects.values("session_key")).delete()
        Contador.objects.filter(expires__lt=ahora).delete()
        CorreosDelDia.objects.filter(dia__lt=timezone.localdate()).delete()
        try:
            self.stdout.write(f"Avisos de borrado enviados: {abandonadas.avisar()}")
        except abandonadas.SinAvisar as error:
            raise CommandError(f"No se ha podido avisar de un borrado: {error}. No se borra nada sin avisar.") from None
