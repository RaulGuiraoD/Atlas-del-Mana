"""Búsqueda por nombre cuando no sale nada o salen demasiados."""

from django.test import TestCase

from comandantes import importacion
from comandantes.memoria import cache
from comandantes.nombres import quiza
from comandantes.paginas import POR_PAGINA

from .cartas import carta


class SinAcertar(TestCase):
    def setUp(self):
        cache.clear()

    def importar(self, *nombres, **extra):
        importacion.importar_cartas([carta(n, **extra) for n in nombres])

    def test_propone_los_que_se_escriben_casi_igual(self):
        self.importar("Krenko, Mob Boss", "Edgar Markov", "Atraxa, Praetors' Voice")
        self.assertEqual(quiza("krneko"), ["Krenko, Mob Boss"])
        self.assertEqual(quiza("edgar marcov"), ["Edgar Markov"])
        self.assertEqual(quiza("zzzz"), [])
        self.assertEqual(quiza("  "), [])

    def test_primero_el_que_empieza_asi(self):
        self.importar("Rona, Sheoldred's Faithful Sheoldred", "Sheoldred, the Apocalypse")
        self.assertEqual(quiza("sheoldrd")[0], "Sheoldred, the Apocalypse")

    def test_no_propone_prohibidas(self):
        self.importar("Golos, Tireless Pilgrim", legalities={"commander": "banned"})
        self.assertEqual(quiza("goloss"), [])

    def test_la_pagina_ayuda_a_seguir(self):
        self.importar("Krenko, Mob Boss")
        pagina = self.client.get("/", {"nombre": "krneko"})
        self.assertContains(pagina, "¿Buscabas alguno de estos?")
        self.assertContains(pagina, "/?nombre=Krenko%2C+Mob+Boss")
        self.assertContains(pagina, 'value="krneko"')
        self.assertContains(self.client.get("/", {"nombre": "zzzz"}), "Prueba con otra palabra")

    def test_no_dice_un_total_falso(self):
        self.importar(*(f"Mago {n}" for n in range(POR_PAGINA + 1)))
        self.assertContains(self.client.get("/", {"nombre": "mago"}), f"Los {POR_PAGINA} primeros comandantes con")
