"""Moverse por las páginas de resultados y de torneos."""

from unittest import mock

from django.http import QueryDict
from django.test import SimpleTestCase, TestCase

from comandantes import importacion
from comandantes.memoria import cache
from comandantes.models import Carta, Importacion, Popularidad
from comandantes.paginacion import leida, paginacion

from .cartas import carta

TODO = {"colores": "any", "mv": "any", "cantidad": "1", "estilo": "any"}


class Calculo(SimpleTestCase):
    def hacer(self, pagina, paginas):
        return paginacion(QueryDict("mv=3&mv=4&pagina=7"), pagina, paginas)

    def test_una_sola_pagina_no_lleva_nada(self):
        self.assertIsNone(self.hacer(1, 1))
        self.assertIsNone(self.hacer(1, 0))

    def test_en_medio(self):
        datos = self.hacer(12, 156)
        destinos = {c: datos[c] for c in ("principio", "atras", "anterior", "siguiente", "adelante", "final")}
        self.assertEqual(destinos, {c: f"mv=3&mv=4&pagina={n}" for c, n in {
            "principio": 1, "atras": 2, "anterior": 11, "siguiente": 13, "adelante": 22, "final": 156}.items()})
        self.assertEqual(datos["campos"], [("mv", "3"), ("mv", "4")])

    def test_los_extremos_no_llevan_a_ninguna_parte(self):
        primera, ultima = self.hacer(1, 156), self.hacer(156, 156)
        for clave in ("principio", "atras", "anterior"):
            self.assertIsNone(primera[clave])
            self.assertIsNotNone(ultima[clave])
        for clave in ("siguiente", "adelante", "final"):
            self.assertIsNotNone(primera[clave])
            self.assertIsNone(ultima[clave])

    def test_los_saltos_no_se_salen(self):
        self.assertEqual(self.hacer(4, 156)["atras"], "mv=3&mv=4&pagina=1")
        self.assertEqual(self.hacer(150, 156)["adelante"], "mv=3&mv=4&pagina=156")

    def test_saltos_y_numero_solo_con_mas_de_15(self):
        self.assertFalse(self.hacer(1, 15)["larga"])
        self.assertTrue(self.hacer(1, 16)["larga"])

    def test_numero_escrito(self):
        for texto, numero in {"3": 3, "0": 1, "0012": 12, "1000": 1000, "5000": 1000, "9" * 6000: 1000}.items():
            self.assertEqual(leida(texto), numero)
        for texto in ("hola", "-1", "2.5", "²", "", None):
            self.assertIsNone(leida(texto))


@mock.patch("comandantes.busqueda.POR_PAGINA", 1)
@mock.patch("comandantes.paginas.POR_PAGINA", 1)
class Paginas(TestCase):
    def setUp(self):
        cache.clear()

    def importar(self, cuantas):
        importacion.importar_cartas([carta(f"Mago {n:02}") for n in range(cuantas)])

    def abrir(self, ruta="/", **datos):
        return self.client.get(ruta, TODO | datos)

    def test_larga(self):
        self.importar(16)
        respuesta = self.abrir(pagina=12)
        for texto in ("Principio", "Anteriores", "Siguientes", "Final", "de 16", "pagina=2\"", "pagina=16\""):
            self.assertContains(respuesta, texto)
        self.assertContains(respuesta, '<input type="hidden" name="mv" value="any">', html=True)
        self.assertContains(respuesta, 'name="pagina"')

    def test_corta(self):
        self.importar(3)
        respuesta = self.abrir(pagina=2)
        self.assertContains(respuesta, "Página 2 de 3")
        self.assertContains(respuesta, "Principio")
        self.assertNotContains(respuesta, 'name="pagina"')
        self.assertNotContains(respuesta, "+10")

    def test_apagados_en_la_primera(self):
        self.importar(3)
        self.assertContains(self.abrir(), 'aria-disabled="true"', count=2)

    def test_una_pagina(self):
        self.importar(1)
        self.assertNotContains(self.abrir(), 'class="paginas')

    def test_pasarse_lleva_a_la_ultima(self):
        self.importar(3)
        for pagina in ("9", "5000"):
            respuesta = self.abrir(pagina=pagina)
            self.assertContains(respuesta, "Página 3 de 3")
            self.assertContains(respuesta, "Mago 02")
        self.assertContains(self.abrir(pagina="0"), "Página 1 de 3")

    def test_lo_que_no_es_un_numero_avisa(self):
        self.importar(3)
        self.assertContains(self.abrir(pagina="hola"), "no es válida")

    def test_la_api_no_cambia(self):
        self.importar(3)
        self.assertEqual(self.abrir("/api/comandantes", pagina=9).json()["resultados"], [])
        self.assertEqual(self.abrir("/api/comandantes", pagina=5000).status_code, 400)

    def test_la_sorpresa_no_tiene_paginas(self):
        self.importar(3)
        self.assertNotContains(self.abrir(sorpresa=1), 'class="paginas')

    def test_en_ingles(self):
        self.importar(16)
        respuesta = self.abrir("/en/")
        for texto in ("First", "Last", "of 16", "Forward 10 pages"):
            self.assertContains(respuesta, texto)

    def test_torneos_usa_la_misma(self):
        self.importar(16)
        for puesto, una in enumerate(Carta.objects.all(), 1):
            Popularidad.objects.create(primera=una, puesto=puesto, mazos=1)
        respuesta = self.client.get("/cedh", {"pagina": 12})
        self.assertContains(respuesta, 'href="?ver=solos&amp;pagina=2"')
        self.assertContains(respuesta, '<input type="hidden" name="ver" value="solos">', html=True)
        self.assertEqual(self.client.get("/cedh", {"pagina": "0"}).context["paginacion"]["pagina"], 1)
        self.assertEqual(self.client.get("/cedh", {"pagina": "99"}).context["paginacion"]["pagina"], 16)
