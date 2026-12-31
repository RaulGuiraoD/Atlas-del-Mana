from django.test import TestCase

from comandantes import importacion
from comandantes.memoria import cache

from .cartas import carta

PAGINAS = ("/", "/partida", "/glosario", "/cuestionario", "/favoritos", "/parecidos")


class Favoritos(TestCase):
    def setUp(self):
        cache.clear()
        importacion.importar_cartas([carta("Ave Sabia")])

    def test_enlace_y_guardado_en_todas_las_paginas(self):
        for url in PAGINAS:
            pagina = self.client.get(url).content.decode()
            self.assertEqual(pagina.count('href="/favoritos"'), 1, url)
            self.assertIn("comandantes/favoritos.js", pagina, url)

    def test_el_corazon_esta_oculto_hasta_que_haya_javascript(self):
        pagina = self.client.get("/", {"nombre": "sabia"})
        self.assertContains(pagina, '<button type="button" class="corazon" aria-pressed="false" hidden', count=1)
        self.assertContains(pagina, 'data-id="id-Ave Sabia"')

    def test_la_pagina_avisa_de_donde_se_guardan(self):
        pagina = self.client.get("/favoritos")
        self.assertContains(pagina, "Se guardan solo en este dispositivo")
        self.assertContains(pagina, "Esta página necesita JavaScript")
        self.assertContains(pagina, "comandantes/mis-favoritos.js")

    def test_el_pie_lo_cuenta(self):
        self.assertContains(self.client.get("/"), "Los favoritos, los artes y el grimorio que elijas y la mesa de la partida al azar se guardan solo en tu dispositivo")

    def test_limite_de_peticiones(self):
        self.addCleanup(cache.clear)
        for _ in range(60):
            self.client.get("/favoritos")
        self.assertEqual(self.client.get("/favoritos").status_code, 429)

    def test_hueco_para_porque_te_ha_gustado(self):
        self.assertContains(self.client.get("/favoritos"), '<div class="porque"></div>', count=1)
