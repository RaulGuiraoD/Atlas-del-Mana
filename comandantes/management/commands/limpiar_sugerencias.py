from django.core.management.base import BaseCommand

from comandantes.sugerencias import limpiar_antiguas
from comandantes.votos import olvidar_huellas, repasar


class Command(BaseCommand):
    help = "Borra las huellas de días anteriores y las sugerencias dudosas de más de 30 días, y vuelve a leer los votos sin reconocer."

    def handle(self, **opciones):
        limpiar_antiguas()
        olvidar_huellas()
        self.stdout.write(f"Votos reconocidos ahora: {repasar()}")
