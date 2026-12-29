import os

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from comandantes import popularidad, topdeck
from comandantes.models import Importacion


class Command(BaseCommand):
    help = "Recalcula lo más jugado en torneos cEDH (necesita TOPDECK_API_KEY)."

    def handle(self, *args, **opciones):
        clave = os.environ.get("TOPDECK_API_KEY")
        if not clave:
            if opciones["verbosity"]:
                self.stdout.write("Falta TOPDECK_API_KEY; no se actualizan los torneos.")
            return
        try:
            total = popularidad.importar(topdeck.torneos(clave))
        except (OSError, ValueError) as error:
            raise CommandError(f"Torneos sin actualizar: {error}")
        Importacion.objects.update_or_create(
            archivo="torneos", defaults={"fecha": timezone.localdate().isoformat()})
        if opciones["verbosity"]:
            self.stdout.write(f"Torneos: {total} comandantes o parejas")
