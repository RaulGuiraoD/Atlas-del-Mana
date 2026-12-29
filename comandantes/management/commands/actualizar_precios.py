import zlib

from django.core.management.base import BaseCommand, CommandError

from comandantes import precios, scryfall
from comandantes.models import Importacion


class Command(BaseCommand):
    help = "Trae el precio más barato de cada comandante."

    def handle(self, *args, **opciones):
        try:
            fecha, url = scryfall.indice()["default_cards"]
            total = precios.importar(scryfall.cartas(url))
        except (OSError, EOFError, ValueError, KeyError, zlib.error) as error:
            raise CommandError(f"Precios sin actualizar: {error}")
        Importacion.objects.update_or_create(archivo="precios", defaults={"fecha": fecha[:10]})
        if opciones["verbosity"]:
            self.stdout.write(f"Precios: {total} cartas, del {fecha[:10]}")
