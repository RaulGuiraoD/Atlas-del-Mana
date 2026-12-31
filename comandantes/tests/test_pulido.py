import re

from django.test import TestCase

from comandantes import importacion
from comandantes.busqueda import POR_PAGINA
from comandantes.memoria import cache

from .cartas import carta

TODO = {"colores": "any", "mv": "any", "cantidad": "any", "estilo": "any"}


class Pulido(TestCase):
    def setUp(self):
        cache.clear()

    def importar(self, cuantas):
        importacion.importar_cartas([carta(f"Elfo {n}") for n in range(cuantas)])

    def test_sin_leyenda_de_obligatorio(self):
        pagina = self.client.get("/").content.decode()
        self.assertNotIn("* obligatorio", pagina)
        self.assertEqual(pagina.count('class="obligatorio"'), 4)

    def test_el_pentagono_tiene_luces_y_un_aura_por_color(self):
        pagina = self.client.get("/").content.decode()
        self.assertEqual(pagina.count('class="cometa"'), 2)
        self.assertEqual(pagina.count('class="aura '), 6)

    def test_las_luces_recorren_las_diez_lineas(self):
        pagina = self.client.get("/").content.decode()
        ruta = re.search(r'class="cola" pathLength="100" d="M([\d. ]+)Z"', pagina)[1].split()
        puntos = list(zip(ruta[::2], ruta[1::2]))
        lineas = {frozenset(par) for par in zip(puntos, puntos[1:] + puntos[:1])}
        self.assertEqual((len(puntos), len(lineas)), (10, 10))

    def test_el_fondo_magico_esta_en_todas_y_no_se_lee(self):
        for url in ("/", "/partida", "/glosario", "/cuestionario"):
            pagina = self.client.get(url).content.decode()
            self.assertEqual(pagina.count('class="magia" aria-hidden="true"'), 1, url)
            self.assertIn("css/fondo.css", pagina, url)

    def test_afinar_es_un_titulo_con_explicacion(self):
        self.assertContains(self.client.get("/"), '<header class="afinar">')

    def test_ofrece_dar_igual_lo_que_falta(self):
        limpio = self.client.get("/")
        self.assertContains(limpio, '<p class="pendiente" hidden>')
        self.assertContains(limpio, 'class="boton otro resto" hidden')

    def test_lo_que_falta_se_dice_junto_a_los_botones(self):
        pagina = self.client.get("/", {"colores": "any"})
        self.assertContains(pagina, '<p class="pendiente"><span role="alert">Te falta marcar: Valor de maná')
        self.assertContains(pagina, 'role="alert"', count=1)

    def test_ver_todos_saca_cada_comandante_una_vez(self):
        self.importar(3)
        todos = "/?colores=any&amp;mv=any&amp;cantidad=1&amp;estilo=any"
        self.assertContains(self.client.get("/"), f'href="{todos}">Ver todos los comandantes</a>')
        self.assertContains(self.client.get("/en/"), f'href="/en{todos}">See all commanders</a>')
        self.assertContains(self.client.get(todos.replace("&amp;", "&")), "3 comandantes")

    def test_dice_en_que_pagina_estas(self):
        self.importar(POR_PAGINA + 1)
        self.assertContains(self.client.get("/", TODO | {"cantidad": "1"}), "Página 1 de 2")
        self.assertContains(self.client.get("/", TODO | {"cantidad": "1", "pagina": "2"}), "Página 2 de 2")

    def test_una_sola_pagina_no_se_numera(self):
        self.importar(1)
        self.assertNotContains(self.client.get("/", TODO), "Página 1")

    def test_sin_resultados_propone_ampliar_los_colores(self):
        self.importar(1)
        nada = TODO | {"colores": ["W", "U"], "mv": "6+"}
        pagina = self.client.get("/", nada | {"exacto": "1"})
        self.assertContains(pagina, "Quita algún filtro")
        self.assertContains(pagina, "Buscar también con menos colores")
        self.assertIn("exacto=0", pagina.context["ampliar"])
        self.assertNotContains(self.client.get("/", nada | {"exacto": "0"}), "Buscar también con menos colores")
