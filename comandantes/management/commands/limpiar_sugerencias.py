from django.core.management.base import BaseCommand

from comandantes.sugerencias import limpiar_antiguas


class Command(BaseCommand):
    help = "Borra las huellas de días anteriores y las sugerencias dudosas de más de 30 días."

    def handle(self, **opciones):
        limpiar_antiguas()
