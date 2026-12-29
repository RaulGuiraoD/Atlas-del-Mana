from unittest import mock

from django.core.management import call_command
from django.test import TestCase

from comandantes.models import Carta

from .cartas import carta

INDICE = {"oracle_cards": ("f1", "url-oracle"), "all_cards": ("f1", "url-todas"), "oracle_tags": ("f1", "url-etiquetas"), "unique_artwork": ("f1", "url-artes")}
ARCHIVOS = {
    "url-etiquetas": [],
    "url-artes": [],
    "url-oracle": [carta("Lider")],
    "url-todas": [{"oracle_id": "id-Lider", "lang": "es", "released_at": "2021-01-01", "printed_name": "Líder"}],
}


# Se sustituye la red, y las correcciones porque nombran cartas que aquí no existen.
@mock.patch("comandantes.estilos.correcciones", lambda: {})
@mock.patch("comandantes.spellbook.combos", lambda: iter(()))
@mock.patch("comandantes.scryfall.catalogo", return_value=set())
@mock.patch("comandantes.scryfall.indice", return_value=INDICE)
@mock.patch("comandantes.scryfall.cartas", side_effect=lambda url: iter(ARCHIVOS[url]))
class ActualizarCartas(TestCase):
    def test_importa_y_no_repite_si_no_hay_cambios(self, cartas, indice, catalogo):
        call_command("actualizar_cartas", verbosity=0)
        self.assertEqual(Carta.objects.get().nombre_es, "Líder")
        call_command("actualizar_cartas", verbosity=0)
        self.assertEqual(cartas.call_count, 4)

    def test_forzar(self, cartas, indice, catalogo):
        call_command("actualizar_cartas", verbosity=0)
        call_command("actualizar_cartas", forzar=True, verbosity=0)
        self.assertEqual(cartas.call_count, 8)
