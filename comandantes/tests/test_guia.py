"""La guía de uso, la cabecera y votar con confirmación."""

import re
from pathlib import Path

from django.test import TestCase, override_settings

from comandantes import guia, importacion
from comandantes.memoria import cache
from comandantes.models import Voto

from .cartas import carta

CSS = Path(__file__).resolve().parent.parent / "static" / "comandantes"


class Guia(TestCase):
    def setUp(self):
        cache.clear()

    def test_cada_apartado_tiene_su_pagina(self):
        for clave, apartado in guia.APARTADOS.items():
            ruta = "/guia" if clave == "buscar" else f"/guia/{clave}"
            for raiz in ("", "/en"):
                pagina = self.client.get(raiz + ruta)
                self.assertEqual(pagina.status_code, 200, raiz + ruta)
                self.assertContains(pagina, 'aria-current="true"', count=1)
        self.assertEqual(self.client.get("/guia/nada").status_code, 404)

    @override_settings(CUENTAS=True)
    def test_cada_bloque_lleva_su_demostracion_y_sus_pasos(self):
        for clave, apartado in guia.APARTADOS.items():
            pagina = self.client.get("/guia" if clave == "buscar" else f"/guia/{clave}").content.decode()
            bloques = [b for b in apartado.bloques if b.clave != "cedh"]
            for bloque in bloques:
                self.assertIn(f'id="{bloque.clave}"', pagina)
            self.assertEqual(pagina.count('class="demo"'), len(bloques))
            # Ningún paso de una demostración se queda sin su explicación.
            for trozo, bloque in zip(pagina.split('<section class="bloque"')[1:], bloques):
                usados = {int(n) for v in re.findall(r'data-(?:paso|mano)="([\d-]+)"', trozo) for n in v.split("-") if n}
                self.assertTrue(usados, bloque.clave)
                self.assertLessEqual(max(usados), len(bloque.pasos), bloque.clave)

    def test_solo_cuenta_lo_que_hay(self):
        self.assertNotContains(self.client.get("/guia/jugar"), 'id="cedh"')
        self.assertNotContains(self.client.get("/guia/tuyo"), 'id="cuenta"')

    def test_las_demostraciones_no_van_sin_parar(self):
        self.assertNotIn("infinite", (CSS / "css" / "guia.css").read_text(encoding="utf-8"))
        codigo = (CSS / "guia.js").read_text(encoding="utf-8")
        for cosa in ("IntersectionObserver", "prefers-reduced-motion", "visibilitychange"):
            self.assertIn(cosa, codigo)

    def test_esta_en_el_mapa(self):
        self.assertContains(self.client.get("/sitemap.xml"), "/guia/jugar")


class Cabecera(TestCase):
    def setUp(self):
        cache.clear()

    def test_sin_interrogantes_y_con_ayuda_en_cada_boton(self):
        for ruta in ("/", "/glosario", "/partida"):
            html = self.client.get(ruta).content.decode()
            cabecera = html[html.index('<header class="cabecera">'):html.index("</header>")]
            self.assertNotIn(">?<", cabecera)
            for boton in re.findall(r'<(?:a|button)[^>]*class="boton-glosario[^>]*>', cabecera):
                self.assertIn("data-pista=", boton)
            self.assertIn('href="/guia"', cabecera)

    def test_el_buscador_del_glosario_va_en_su_linea(self):
        css = (CSS / "css" / "glosario.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"\.cabecera > \.buscador \{[^}]*grid-row: 2")


class ConfirmarElVoto(TestCase):
    RUTA = "/comandante/abeja"

    def setUp(self):
        cache.clear()
        importacion.importar_cartas([carta("Abeja")])

    def test_se_pregunta_antes(self):
        codigo = (CSS / "comandante.js").read_text(encoding="utf-8")
        self.assertIn("Avisos.confirmar", codigo)
        self.assertIn("requestSubmit", codigo)

    def test_se_puede_quitar_el_propio(self):
        self.client.get(self.RUTA)  # como cualquiera, antes abre la página
        self.client.post(self.RUTA, {"estilo": "mill"}, REMOTE_ADDR="1.1.1.1")
        self.client.post(self.RUTA, {"estilo": "mill"}, REMOTE_ADDR="2.2.2.2")
        self.assertContains(self.client.get(self.RUTA, REMOTE_ADDR="1.1.1.1"), 'name="quitar"')
        self.client.post(self.RUTA, {"quitar": "1"}, REMOTE_ADDR="1.1.1.1")
        self.assertEqual(Voto.objects.count(), 1)
        self.assertNotContains(self.client.get(self.RUTA, REMOTE_ADDR="1.1.1.1"), 'name="quitar"')
        self.client.post(self.RUTA, {"quitar": "1"}, REMOTE_ADDR="3.3.3.3")
        self.assertEqual(Voto.objects.count(), 1)
