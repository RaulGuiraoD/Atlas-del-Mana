"""Tipo y texto de las cartas en español."""

import json
import re

from django.test import SimpleTestCase

from comandantes import cartas_es
from comandantes.models import Carta


def texto(ingles, impreso=""):
    return cartas_es.texto(Carta(texto_en=ingles, texto_es=impreso))


class Textos(SimpleTestCase):
    def test_manda_el_impreso(self):
        self.assertEqual(texto("Flying", "Vuela"), "Vuela")

    def test_sin_impreso_se_traduce(self):
        self.assertEqual(texto("Flying, haste\nWhenever you sacrifice a creature, draw a card."),
                         "Vuela, prisa.\nSiempre que sacrifiques una criatura, roba una carta.")

    def test_los_recordatorios_van_aparte(self):
        self.assertEqual(texto("{1}, Sacrifice an artifact: You get {E}{E} (two energy counters)."),
                         "{1}, sacrificar un artefacto: Obtienes {E}{E} (dos contadores de energía).")

    def test_impreso_en_ingles_o_a_medias_no_sirve(self):
        ingles = "Whenever you sacrifice a creature, draw a card."
        for malo in (ingles, "Vuela."):
            self.assertEqual(texto(ingles, malo), "Siempre que sacrifiques una criatura, roba una carta.")

    def test_nunca_se_mezclan_idiomas(self):
        ingles = "Flying\nAlgo que todavía no hemos traducido."
        self.assertEqual(texto(ingles), ingles)
        self.assertTrue(cartas_es.falta(Carta(texto_en=ingles)))

    def test_simbolos_mal_escritos(self):
        self.assertEqual(texto("{1}{U}: X", "{1U}: X"), "{1}{U}: X")
        self.assertEqual(texto("{W/B}: X", "{WB}: X"), "{W/B}: X")
        self.assertEqual(texto("{2}{G/W}: X", "{2(G/W)}: X"), "{2}{G/W}: X")
        self.assertEqual(texto("{T}, {E}: X", "{T}, {E}: X"), "{T}, {E}: X")

    def test_las_frases_conservan_simbolos_y_cifras(self):
        frases = json.loads(cartas_es.ARCHIVO.read_text(encoding="utf-8"))["frases"]
        for ingles, espanol in frases.items():
            for dibujo in (r"\{[^}]+\}", r"[+\-−]\w+/[+\-−]\w+"):
                self.assertEqual(sorted(re.findall(dibujo, ingles)), sorted(re.findall(dibujo, espanol)), ingles)


class Tipos(SimpleTestCase):
    def test_se_componen_como_los_impresos(self):
        for ingles, espanol in {
            "Legendary Creature — Elf Druid": "Criatura legendaria — Druida elfo",
            "Legendary Artifact — Vehicle": "Artefacto legendario — Vehículo",
            "Legendary Creature — Time Lord Doctor": "Criatura legendaria — Doctor Señor del Tiempo",
            "Legendary Planeswalker — Jace": "Planeswalker legendario — Jace",
            "Legendary Creature — Bear // Sorcery — Adventure": "Criatura legendaria — Oso // Conjuro — Aventura",
        }.items():
            self.assertEqual(cartas_es.tipo(Carta(tipo_en=ingles)), espanol)
