from unittest import mock

from django.test import TestCase

from comandantes import importacion
from comandantes.memoria import cache

from .cartas import carta

TODO = {"colores": "any", "mv": "any", "cantidad": "any", "estilo": "any"}


class Inicio(TestCase):
    def setUp(self):
        cache.clear()
        importacion.importar_cartas([
            carta("Mago", color_identity=["U", "R"], type_line="Legendary Creature — Wizard"),
            carta("Elfo", type_line="Legendary Creature — Elf"),
        ])

    def abrir(self, **datos):
        return self.client.get("/", datos)

    def nombres(self, respuesta):
        return [c["nombre"] for grupo in respuesta.context["resultados"] for c in grupo["cartas"]]

    def test_sin_buscar_muestra_los_filtros(self):
        respuesta = self.abrir()
        self.assertContains(respuesta, 'name="colores"')
        self.assertContains(respuesta, 'name="estilo"')
        self.assertContains(respuesta, "Fan Content Policy")
        self.assertIsNone(respuesta.context["resultados"])

    def test_varias_casillas_de_un_filtro(self):
        respuesta = self.abrir(**{**TODO, "colores": ["U", "R"]})
        self.assertEqual(self.nombres(respuesta), ["Mago"])

    def test_filtro_opcional(self):
        self.assertEqual(self.nombres(self.abrir(**TODO, raza="elf")), ["Elfo"])

    def test_avisa_de_los_obligatorios_sin_marcar(self):
        respuesta = self.abrir(colores="any")
        self.assertContains(respuesta, "Valor de maná, Uno o dos comandantes, Estilo de juego")
        self.assertIsNone(respuesta.context["resultados"])

    def test_no_refleja_codigo(self):
        respuesta = self.abrir(**TODO, raza="<script>alert(1)</script>")
        self.assertNotContains(respuesta, "<script>alert")
        self.assertIsNone(respuesta.context["resultados"])

    def test_politica_de_contenido(self):
        politica = self.abrir()["Content-Security-Policy"]
        self.assertIn("default-src 'self'", politica)
        self.assertIn("https://cards.scryfall.io", politica)

    def test_sin_resultados(self):
        self.assertContains(self.abrir(**{**TODO, "colores": "W"}), "No hay ningún comandante")

    @mock.patch("rest_framework.throttling.AnonRateThrottle.allow_request", return_value=False)
    def test_limite_de_peticiones(self, limite):
        self.assertEqual(self.abrir(**TODO).status_code, 429)
