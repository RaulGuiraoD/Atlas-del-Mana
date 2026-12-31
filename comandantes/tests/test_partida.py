from django.test import TestCase

from comandantes import importacion
from comandantes.memoria import cache

from .cartas import carta


class Base(TestCase):
    def setUp(self):
        cache.clear()
        importacion.importar_cartas([carta("Éowyn, Dama"), carta("Ave Sabia"), carta("Vetada", legalities={"commander": "banned"})])


class PorNombre(Base):
    def test_api_sin_acentos_ni_mayusculas(self):
        datos = self.client.get("/api/nombres", {"q": "eowyn"}).json()
        self.assertEqual([c["nombre"] for c in datos], ["Éowyn, Dama"])
        self.assertIn("imagen", datos[0])

    def test_api_pide_al_menos_dos_letras_y_no_saca_prohibidas(self):
        self.assertEqual(self.client.get("/api/nombres", {"q": "a"}).json(), [])
        self.assertEqual(self.client.get("/api/nombres", {"q": "vetada"}).json(), [])

    def test_la_web_busca_por_nombre(self):
        pagina = self.client.get("/", {"nombre": "sabia"}).content.decode()
        self.assertIn("Ave Sabia", pagina)
        self.assertNotIn("Éowyn", pagina)
        self.assertNotIn("Sale por:", pagina)

    def test_sin_coincidencias(self):
        pagina = self.client.get("/", {"nombre": "<script>x"}).content.decode()
        self.assertIn("Ningún comandante se llama así", pagina)
        self.assertNotIn("<script>x", pagina)


class Portada(Base):
    def test_partida_en_la_cabecera_y_cuestionario_en_los_filtros(self):
        pagina = self.client.get("/").content.decode()
        cabecera, filtros = pagina.split('<main id="vista">')
        self.assertIn('href="/partida"', cabecera)
        self.assertNotIn('href="/cuestionario"', cabecera)
        self.assertIn('href="/cuestionario"', filtros)
        self.assertIn('name="nombre"', filtros)

    def test_pagina_de_partida(self):
        pagina = self.client.get("/partida").content.decode()
        self.assertIn("Partida al azar", pagina)
        self.assertIn("comandantes/partida.js", pagina)


class Afinidad(Base):
    def pagina(self, estilo):
        importacion.importar_estilos([], {"Ave Sabia": {"añadir": ["voltron"]}})
        datos = {"colores": "G", "mv": "any", "cantidad": "1", "estilo": estilo}
        return self.client.get("/", datos).content.decode()

    def test_cuenta_lo_que_cumple_de_lo_marcado(self):
        self.assertIn("Coincide en 1 de 3", self.pagina("voltron,tokens,combo"))

    def test_con_un_solo_criterio_no_aporta(self):
        self.assertNotIn("Coincide en", self.pagina("voltron"))
