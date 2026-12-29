import zlib

from django.core.management.base import BaseCommand

from comandantes import cartas_es, combos, estilos, importacion, scryfall, spellbook
from comandantes.models import Carta, Importacion


class Command(BaseCommand):
    help = "Trae las cartas nuevas de Scryfall y recalcula las parejas."

    def add_arguments(self, parser):
        parser.add_argument("--forzar", action="store_true", help="Importa aunque no haya cambios.")

    def de_combo(self):
        """Si Commander Spellbook falla, se sigue con los combos que ya había."""
        try:
            return combos.comandantes(spellbook.combos()) or None
        except (OSError, EOFError, ValueError, KeyError, TypeError, zlib.error) as error:
            self.stderr.write(f"Combos sin actualizar: {error}")

    def handle(self, *args, forzar, **opciones):
        indice = scryfall.indice()
        def importar_cartas(cartas):
            catalogos = {
                "habilidad": scryfall.catalogo("keyword-abilities"),
                "mecanica": scryfall.catalogo("keyword-actions") | scryfall.catalogo("ability-words"),
            }
            return importacion.importar_cartas(cartas, catalogos)

        def importar_estilos(etiquetas):
            return importacion.importar_estilos(etiquetas, estilos.correcciones(), self.de_combo())

        pasos = [
            ("oracle_cards", importar_cartas),
            ("all_cards", importacion.importar_impresiones),
            ("oracle_tags", importar_estilos),
            ("unique_artwork", importacion.importar_artes),
        ]
        nuevas_cartas = False
        for archivo, importar in pasos:
            fecha, url = indice[archivo]
            al_dia = Importacion.objects.filter(archivo=archivo, fecha=fecha).exists()
            # Con cartas nuevas hay que volver a buscar su texto en español.
            if al_dia and not forzar and not nuevas_cartas:
                continue
            total = importar(scryfall.cartas(url))
            Importacion.objects.update_or_create(archivo=archivo, defaults={"fecha": fecha})
            nuevas_cartas = True
            if opciones["verbosity"]:
                self.stdout.write(f"{archivo}: {total} cartas")
        if nuevas_cartas:
            parejas = importacion.calcular_parejas()
            if opciones["verbosity"]:
                self.stdout.write(f"Parejas: {parejas}")
                sin = [c.nombre_en for c in Carta.objects.filter(prohibida=False) if cartas_es.falta(c)]
                self.stdout.write(f"Sin texto en español: {len(sin)} {', '.join(sin)}")
