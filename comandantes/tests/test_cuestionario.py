import re
from html import unescape
from urllib.parse import parse_qs, urlparse

from django.contrib.staticfiles import finders
from django.test import TestCase

from comandantes import cuestionario, importacion
from comandantes.memoria import cache

from .cartas import carta

TODO = {"victoria": "combo", "turno": "hechizos", "mesa": "pactar", "colores": ["G"], "ritmo": "tarde"}


class Base(TestCase):
    def setUp(self):
        cache.clear()
        importacion.importar_cartas([carta("Ave Sabia")])


class Cuestionario(Base):
    def test_muestra_las_cinco_preguntas(self):
        pagina = self.client.get("/cuestionario").content.decode()
        self.assertEqual(pagina.count("<fieldset"), 5)
        self.assertNotIn('class="aviso"', pagina)

    def test_lleva_a_una_busqueda_con_resultados_aunque_haya_que_aflojar(self):
        respuesta = self.client.get("/cuestionario", TODO)
        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(respuesta.url.startswith("/?"))
        self.assertIn("Ave Sabia", self.client.get(respuesta.url).content.decode())

    def test_respeta_lo_respondido_si_ya_hay_resultados(self):
        respuestas = {**TODO, "colores": ["G"], "ritmo": "pronto", "victoria": "atacar"}
        importacion.importar_estilos([], {"Ave Sabia": {"añadir": ["voltron"]}})
        consulta = parse_qs(urlparse(self.client.get("/cuestionario", respuestas).url).query)
        self.assertEqual(consulta["colores"], ["G"])
        self.assertEqual(consulta["mv"], ["1-2", "3"])
        self.assertIn("voltron", consulta["estilo"])

    def test_avisa_si_falta_o_sobra(self):
        for respuestas in ({"victoria": "combo"}, {**TODO, "mesa": "<script>"}, {**TODO, "colores": ["X"]}):
            respuesta = self.client.get("/cuestionario", respuestas)
            self.assertEqual(respuesta.status_code, 200)
            self.assertIn('class="aviso"', respuesta.content.decode())
            self.assertNotIn("<script>alert", respuesta.content.decode())

    def test_todos_los_estilos_que_usa_existen(self):
        from comandantes.estilos import ESTILOS
        for pregunta in cuestionario.PREGUNTAS:
            for opcion in pregunta.opciones:
                self.assertLessEqual(set(opcion.filtros.get("estilo", [])), set(ESTILOS))

    def test_se_llega_desde_el_inicio(self):
        self.assertIn('href="/cuestionario"', self.client.get("/").content.decode())


class Compartir(Base):
    busqueda = {"colores": "G", "mv": "any", "cantidad": "1", "estilo": "any"}

    def test_boton_sin_sorpresa_ni_pagina(self):
        pagina = self.client.get("/", {**self.busqueda, "sorpresa": "1", "pagina": "1"}).content.decode()
        enlace = unescape(re.search(r'class="boton suave compartir" href="([^"]+)"', pagina)[1])
        self.assertNotIn("sorpresa", enlace)
        self.assertNotIn("pagina", enlace)
        self.assertIn("colores=G", enlace)

    def test_vista_previa_con_imagen(self):
        pagina = self.client.get("/", self.busqueda).content.decode()
        self.assertIn('property="og:image" content="http://testserver/static/comandantes/logo/compartir.png"', pagina)
        self.assertIn('property="og:description" content="1 comandante', pagina)
        self.assertIsNotNone(finders.find("comandantes/logo/compartir.png"))
