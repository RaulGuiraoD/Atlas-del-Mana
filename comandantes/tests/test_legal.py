"""Privacidad, cookies y condiciones: que estén en todas partes y que digan la verdad."""

import re
from pathlib import Path
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase, override_settings

from comandantes import legal
from comandantes.memoria import cache
from cuentas.abandonadas import DIAS_DE_AVISO, DIAS_SIN_VERIFICAR, MESES_SIN_USO

APP = Path(__file__).parent.parent
SCRIPTS = APP / "static" / "comandantes"
PAGINAS = ("/", "/glosario", "/partida", "/cuestionario", "/favoritos", "/parecidos", "/sugerencias", "/cedh")
LEGALES = ("/privacidad", "/cookies", "/condiciones")


class Paginas(TestCase):
    def setUp(self):
        cache.clear()

    def html(self, ruta):
        return self.client.get(ruta).content.decode()

    def test_existen_en_los_dos_idiomas(self):
        for ruta in LEGALES:
            for raiz in ("", "/en"):
                with self.subTest(raiz + ruta):
                    pagina = self.client.get(raiz + ruta)
                    self.assertContains(pagina, '<article class="legal"')
                    self.assertContains(pagina, "Raúl Guirao Díaz" if ruta != "/cookies" else "atlas-grimorio")

    def test_se_llega_desde_el_pie_de_todas(self):
        for ruta in PAGINAS + LEGALES:
            for raiz in ("", "/en"):
                pie = re.search(r"<footer.*?</footer>", self.html(raiz + ruta), re.S)[0]
                for legal_ in LEGALES:
                    self.assertIn(f'href="{raiz}{legal_}"', pie, ruta)

    def test_el_aviso_esta_escondido_hasta_que_haga_falta(self):
        for ruta in PAGINAS + LEGALES:
            pagina = self.html(ruta)
            self.assertRegex(pagina, r'<section class="aviso-cookies"[^>]* hidden>')
            self.assertIn("comandantes/cookies.js", pagina)
            self.assertIn("css/legal.css", pagina)
            # Tiene que decidir antes de que nadie guarde nada.
            self.assertLess(pagina.index("comandantes/permisos.js"), pagina.index("comandantes/grimorio.js"), ruta)

    def test_rechazar_y_aceptar_pesan_lo_mismo(self):
        for ruta in ("/", "/cookies"):
            pagina = self.html(ruta)
            for caja in re.findall(r'<div class="mandos-cookies.*?</div>', pagina, re.S):
                clases = {accion: clase for clase, accion in re.findall(r'<button type="button" class="([^"]*)" data-cookies="(\w+)"', caja)}
                self.assertEqual(clases["rechazar"], clases["aceptar"])

    def test_los_plazos_y_lo_que_se_guarda_coinciden_en_los_dos_idiomas(self):
        nombres = lambda html: re.findall(r"<code>([\w-]+)</code>", html)
        self.assertEqual(nombres(self.html("/cookies")), nombres(self.html("/en/cookies")))
        numeros = lambda html: re.findall(r"\d+", re.sub(r"<[^>]*>", " ", re.search(r"<article.*?</article>", html, re.S)[0]))
        for ruta in LEGALES:
            self.assertEqual(sorted(numeros(self.html(ruta))), sorted(numeros(self.html("/en" + ruta))), ruta)

    def test_sin_correo_se_contacta_por_github_y_con_correo_por_el(self):
        with patch.object(legal, "CONTACTO", ""):
            self.assertIn(legal.REPOSITORIO, self.html("/privacidad"))
        with patch.object(legal, "CONTACTO", "hola@ejemplo.com"):
            pagina = self.html("/privacidad")
            self.assertIn('href="mailto:hola@ejemplo.com"', pagina)

    def test_no_quedan_huecos_por_rellenar(self):
        for ruta in LEGALES:
            self.assertNotRegex(re.search(r"<article.*?</article>", self.html(ruta), re.S)[0], r"\[[A-ZÁÉÍÓÚÑ ]{4,}\]")


@override_settings(CUENTAS=True)
class ConCuentas(Paginas):
    """Con las cuentas encendidas, los mismos exámenes y lo que se añade."""

    def test_lo_de_las_cuentas_solo_sale_con_ellas(self):
        for ruta, texto in (("/privacidad", "Si creas una cuenta"), ("/en/privacidad", "If you create an account"), ("/condiciones", "Tu cuenta"), ("/en/condiciones", "Your account"), ("/", "La cuenta es opcional"), ("/en/", "Accounts are optional")):
            with self.subTest(ruta):
                self.assertIn(texto, self.html(ruta))
                with self.settings(CUENTAS=False):
                    self.assertNotIn(texto, self.html(ruta))
        self.assertNotIn("sin registro", self.html("/"))

    def test_los_plazos_son_los_del_codigo(self):
        texto = self.html("/privacidad")
        for plazo in (f"{MESES_SIN_USO} meses", f"{DIAS_DE_AVISO} días", f"{DIAS_SIN_VERIFICAR} días"):
            self.assertIn(plazo, texto)

    def test_google_solo_si_se_puede_entrar_con_el(self):
        with self.settings(GOOGLE=False):
            self.assertNotIn("Si entras con Google", self.html("/privacidad"))
        with self.settings(GOOGLE=True):
            self.assertIn("Si entras con Google", self.html("/privacidad"))
            self.assertIn("If you sign in with Google", self.html("/en/privacidad"))


class LoQueSeGuarda(SimpleTestCase):
    def script(self, nombre):
        return (SCRIPTS / nombre).read_text(encoding="utf-8")

    def test_todo_lo_guardado_sale_en_la_pagina_de_cookies(self):
        usadas = set()
        for archivo in SCRIPTS.glob("*.js"):
            usadas |= set(re.findall(r'"(atlas-[\w-]+)"', archivo.read_text(encoding="utf-8")))
        for idioma in ("es", "en"):
            texto = (APP / f"templates/comandantes/legal/cookies.{idioma}.html").read_text(encoding="utf-8")
            contadas = set(re.findall(r"<code>([\w-]+)</code>", texto))
            self.assertEqual(usadas | {"csrftoken", "sessionid"}, contadas)

    def test_lo_que_se_puede_apagar_pide_permiso(self):
        for nombre in ("grimorio.js", "artes.js", "partida.js"):
            self.assertIn("Permisos.guardar(", self.script(nombre))
            self.assertNotIn("localStorage.setItem", self.script(nombre), nombre)

    def test_seis_meses(self):
        self.assertIn("setMonth(fecha.getMonth() + 6)", self.script("permisos.js"))
        self.assertIn("6 meses", (APP / "templates/comandantes/legal/cookies.es.html").read_text(encoding="utf-8"))
