from django.contrib.staticfiles import finders
from django.test import TestCase

from comandantes import importacion
from comandantes.memoria import cache

from .cartas import carta


class LibroDelGlosario(TestCase):
    def setUp(self):
        cache.clear()
        importacion.importar_cartas([
            carta("Aguila", keywords=["Flying", "Haste"], type_line="Legendary Creature — Bird Wizard"),
            carta("Gorrion", keywords=["Flying"], type_line="Legendary Creature — Bird",
                  image_uris={"normal": "https://cards.scryfall.io/gorrion.jpg"}),
            carta("Compa", oracle_text="Partner"),
        ])

    def termino(self, clave, nombre):
        secciones = self.client.get("/glosario").context["secciones"]
        seccion = next(s for s in secciones if s["clave"] == clave)
        return next(t for t in seccion["terminos"] if t["nombre"] == nombre)

    def test_cada_termino_trae_la_carta_mas_sencilla_de_ejemplo(self):
        self.assertEqual(self.termino("habilidad", "Vuela")["ejemplos"][0]["nombre"], "Gorrion")
        self.assertEqual(self.termino("raza", "Bird")["ejemplos"][0]["imagen"], "https://cards.scryfall.io/gorrion.jpg")

    def test_los_tipos_de_pareja_tambien(self):
        self.assertEqual(self.termino("pareja", "Partner")["ejemplos"][0]["nombre"], "Compa")

    def test_sin_cartas_no_hay_ejemplo(self):
        self.assertEqual(self.termino("estilo", "Combo")["ejemplos"], [])

    def test_la_pagina_es_un_libro_con_sus_cartas(self):
        respuesta = self.client.get("/glosario")
        self.assertContains(respuesta, 'class="tomo"')
        self.assertContains(respuesta, "gorrion.jpg")
        self.assertContains(respuesta, "glosario.js")


class Cabecera(TestCase):
    def setUp(self):
        cache.clear()

    def test_el_glosario_se_ve_como_boton(self):
        self.assertContains(self.client.get("/"), 'class="boton-glosario"')

    def test_los_dibujos_del_fondo_existen(self):
        for archivo in ("pergamino.jpg", "marcas.svg"):
            self.assertIsNotNone(finders.find(f"comandantes/fondo/{archivo}"), archivo)
