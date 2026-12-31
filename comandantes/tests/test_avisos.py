"""Nada debe salir con el aspecto del navegador: ventanas, avisos, ayudas y páginas de error."""

import re
from pathlib import Path
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings

APP = Path(__file__).parent.parent
PAGINAS = ["/", "/glosario", "/partida", "/cuestionario", "/favoritos", "/parecidos", "/sugerencias", "/privacidad", "/cookies", "/condiciones"]


class Avisos(TestCase):
    def setUp(self):
        cache.clear()

    def test_estan_en_todas_las_paginas(self):
        for ruta in PAGINAS:
            with self.subTest(ruta):
                pagina = self.client.get(ruta).content.decode()
                self.assertIn("comandantes/avisos.js", pagina)
                self.assertIn("css/avisos.css", pagina)

    def test_sin_ventanas_del_navegador(self):
        for archivo in (APP / "static" / "comandantes").glob("*.js"):
            with self.subTest(archivo.name):
                self.assertNotRegex(archivo.read_text(encoding="utf-8"), r"(?<![\w.])(alert|confirm|prompt)\(|\.title = ")

    def test_sin_ayudas_del_navegador(self):
        for archivo in (APP / "templates").rglob("*.html"):
            with self.subTest(archivo.name):
                self.assertNotRegex(archivo.read_text(encoding="utf-8"), r'\stitle="')

    def test_los_buscadores_no_sacan_el_historial(self):
        for ruta in PAGINAS:
            for campo in re.findall(r'<input[^>]*type="search"[^>]*>', self.client.get(ruta).content.decode()):
                with self.subTest(ruta, campo=campo):
                    self.assertIn('autocomplete="off"', campo)

    @override_settings(DEBUG=False)
    def test_pagina_que_no_existe(self):
        respuesta = self.client.get("/no-existe")
        self.assertContains(respuesta, "Esta página no está en el atlas", status_code=404)
        self.assertContains(respuesta, "css/grimorios.css", status_code=404)

    @override_settings(DEBUG=False)
    def test_error_propio(self):
        self.client.raise_request_exception = False
        with patch("comandantes.paginas.secciones", side_effect=RuntimeError):
            respuesta = self.client.get("/glosario")
        self.assertContains(respuesta, "Algo ha fallado", status_code=500)

    def test_demasiadas_peticiones(self):
        with patch("comandantes.paginas.AnonRateThrottle.allow_request", return_value=False):
            for ruta in PAGINAS:
                self.assertContains(self.client.get(ruta), "Demasiadas peticiones", status_code=429)
                self.assertContains(self.client.get(ruta), "css/base.css", status_code=429)
