from django.test import TestCase

from comandantes import importacion
from comandantes.models import Carta, Pareja

from .cartas import carta


class Importar(TestCase):
    def test_guarda_solo_comandantes_y_trasfondos(self):
        importacion.importar_cartas([
            carta("Lider", color_identity=["G", "B"]),
            carta("Bicho", type_line="Creature — Elf"),
            carta("Pasado", type_line="Legendary Enchantment — Background"),
        ])
        self.assertEqual(set(Carta.objects.values_list("nombre_en", flat=True)), {"Lider", "Pasado"})
        self.assertEqual(Carta.objects.get(nombre_en="Lider").identidad, "BG")

    def test_no_borra_ni_pisa_la_revision(self):
        importacion.importar_cartas([carta("Lider")])
        Carta.objects.update(pendiente_revision=False)
        importacion.importar_cartas([carta("Otro")])
        importacion.importar_cartas([carta("Lider", oracle_text="Errata")])
        lider = Carta.objects.get(nombre_en="Lider")
        self.assertFalse(lider.pendiente_revision)
        self.assertEqual(lider.texto_en, "Errata")
        self.assertEqual(Carta.objects.count(), 2)

    def test_espanol_usa_la_edicion_mas_reciente(self):
        importacion.importar_cartas([carta("Lider")])
        base = {"oracle_id": "id-Lider", "lang": "es"}
        importacion.importar_impresiones([
            {**base, "released_at": "2022-01-01", "printed_name": "Nuevo", "printed_text": "Vuela"},
            {**base, "released_at": "2019-01-01", "printed_name": "Viejo"},
            {**base, "lang": "fr", "released_at": "2025-01-01", "printed_name": "Chef"},
        ])
        lider = Carta.objects.get()
        self.assertEqual((lider.nombre_es, lider.texto_es), ("Nuevo", "Vuela"))

    def test_parejas(self):
        importacion.importar_cartas([
            carta("A", oracle_text="Partner", color_identity=["W"]),
            carta("B", oracle_text="Partner", color_identity=["U"]),
            carta("C", oracle_text="Partner with D"),
            carta("D", oracle_text="Partner with C"),
            carta("Elige", oracle_text="Choose a Background"),
            carta("Fondo", type_line="Legendary Enchantment — Background"),
            carta("Acomp", oracle_text="Doctor's companion"),
            carta("Doc", type_line="Legendary Creature — Time Lord Doctor"),
        ])
        importacion.calcular_parejas()
        parejas = {frozenset((p.primera.nombre_en, p.segunda.nombre_en)) for p in Pareja.objects.all()}
        self.assertEqual(parejas, {frozenset(x) for x in (("A", "B"), ("C", "D"), ("Elige", "Fondo"), ("Acomp", "Doc"))})
        self.assertEqual(Pareja.objects.get(primera__nombre_en="A").identidad, "WU")
