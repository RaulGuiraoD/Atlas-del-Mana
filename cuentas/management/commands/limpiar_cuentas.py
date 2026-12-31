from datetime import timedelta

from allauth.account.models import EmailAddress
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand
from django.db.models import Exists, OuterRef
from django.utils import timezone

from cuentas.models import Contador, CorreosDelDia, Sesion

DIAS_SIN_VERIFICAR = 7


class Command(BaseCommand):
    help = "Borra las cuentas sin verificar de más de 7 días, las sesiones caducadas y los contadores que ya no cuentan."

    def handle(self, **opciones):
        ahora = timezone.now()
        verificado = EmailAddress.objects.filter(user=OuterRef("pk"), verified=True)
        _, borradas = User.objects.filter(
            ~Exists(verificado), is_staff=False, is_superuser=False, date_joined__lt=ahora - timedelta(days=DIAS_SIN_VERIFICAR),
        ).delete()
        Session.objects.filter(expire_date__lt=ahora).delete()
        Sesion.objects.exclude(clave__in=Session.objects.values("session_key")).delete()
        Contador.objects.filter(expires__lt=ahora).delete()
        CorreosDelDia.objects.filter(dia__lt=timezone.localdate()).delete()
        self.stdout.write(f"Cuentas sin verificar borradas: {borradas.get('auth.User', 0)}")
