"""La web en español y en inglés; el nombre de las cartas, siempre en inglés."""

import json
import re
from pathlib import Path

from django.test import SimpleTestCase, TestCase

from comandantes import importacion
from comandantes.idioma import textos
from comandantes.memoria import cache
from comandantes.models import Carta

from .cartas import carta
from .textos import IGUALES, huecos, todos

CARPETA = Path(__file__).resolve().parent.parent
PAGINAS = ["/", "/glosario", "/cuestionario", "/partida", "/favoritos", "/sugerencias", "/cedh", "/parecidos", "/privacidad", "/cookies", "/condiciones", "/guia", "/guia/comandantes", "/guia/jugar", "/guia/glosario", "/guia/tuyo"]


def leer(nombre):
    return json.loads((CARPETA / nombre).read_text(encoding="utf-8"))


class Traducciones(SimpleTestCase):
    def test_no_falta_ningun_texto(self):
        # Los estilos que ya se llaman igual en inglés no necesitan traducción.
        from comandantes.estilos import ESTILOS
        sin = todos() - set(textos()) - {e.nombre for e in ESTILOS.values()} - IGUALES - {"Partner"}
        self.assertEqual(sin, set())

    def test_no_sobra_ninguno(self):
        self.assertEqual(set(textos()) - todos(), set())

    def test_mismos_huecos(self):
        for es, en in textos().items():
            self.assertEqual(huecos(es), huecos(en), es)

    def test_glosario_y_explicaciones_completos(self):
        for nombre in ("glosario", "glosario_detalles"):
            es, en = leer(f"{nombre}.json"), leer(f"{nombre}_en.json")
            self.assertEqual({g: set(v) for g, v in es.items()}, {g: set(v) for g, v in en.items()})
        es, en = leer("explicaciones.json"), leer("explicaciones_en.json")
        sin_principal = {c: set(v) - {"principal"} for c, v in es.items()}
        self.assertEqual({c: v for c, v in sin_principal.items() if v}, {c: set(v) for c, v in en.items()})

    def test_los_scripts_tienen_todo_traducido(self):
        carpeta = CARPETA / "static/comandantes"
        diccionario = dict(re.findall(r'^    ("(?:[^"\\]|\\.)*"): ("(?:[^"\\]|\\.)*"),$', (carpeta / "idioma.js").read_text(encoding="utf-8"), re.M))
        usados = set()
        for archivo in carpeta.glob("*.js"):
            if archivo.name != "idioma.js":
                usados |= set(re.findall(r'Idioma\.t\(("(?:[^"\\]|\\.)*")', archivo.read_text(encoding="utf-8")))
        self.assertEqual(usados, set(diccionario))
        for es, en in diccionario.items():
            self.assertEqual(huecos(es), huecos(en), es)


class Paginas(TestCase):
    @classmethod
    def setUpTestData(cls):
        importacion.importar_cartas([
            carta("Aminatou, Veil Piercer", oracle_text="Flying, haste\nWhenever you sacrifice a creature, draw a card."),
            carta("Aminatou, the Fateshifter", oracle_text="Whenever you gain life, draw a card."),
        ])
        Carta.objects.filter(nombre_en__contains="Fateshifter").update(
            nombre_es="Aminatou, la Altera Destinos", tipo_es="Criatura legendaria", texto_es="Siempre que ganes vidas, roba una carta.")

    def setUp(self):
        cache.clear()

    def test_en_espanol_todas_las_descripciones_van_en_espanol(self):
        pagina = self.client.get("/", {"nombre": "aminatou"})
        self.assertContains(pagina, "Aminatou, the Fateshifter")
        self.assertContains(pagina, "Siempre que ganes vidas, roba una carta.")
        self.assertContains(pagina, "Vuela, prisa.<br>Siempre que sacrifiques una criatura, roba una carta.")
        self.assertNotContains(pagina, "Whenever")
        self.assertNotContains(pagina, "Legendary")
        # Solo se avisa en la que no tiene texto impreso en español.
        self.assertContains(pagina, "Texto traducido por el Atlas", count=1)

    def test_la_api_solo_da_el_espanol_impreso(self):
        datos = self.client.get("/api/comandantes?colores=any&mv=any&cantidad=any&estilo=any").json()
        textos = {c["nombre_en"]: c["texto"] for r in datos["resultados"] for c in r["cartas"]}
        self.assertEqual(textos["Aminatou, the Fateshifter"], "Siempre que ganes vidas, roba una carta.")
        self.assertIn("Whenever", textos["Aminatou, Veil Piercer"])

    def test_en_ingles_todas_van_en_ingles(self):
        pagina = self.client.get("/en/", {"nombre": "aminatou"})
        self.assertContains(pagina, "Whenever you gain life")
        self.assertContains(pagina, "Whenever you sacrifice a creature")
        self.assertNotContains(pagina, "Siempre que")
        self.assertNotContains(pagina, "Texto traducido")

    def test_se_encuentran_tambien_por_su_nombre_en_espanol(self):
        self.assertContains(self.client.get("/", {"nombre": "altera destinos"}), "Aminatou, the Fateshifter")

    def test_cada_pagina_en_su_idioma(self):
        for ruta in PAGINAS:
            es, en = self.client.get(ruta), self.client.get("/en" + ruta)
            self.assertEqual(es.status_code, en.status_code, ruta)
            self.assertContains(es, '<html lang="es">', status_code=es.status_code)
            self.assertContains(en, '<html lang="en">', status_code=en.status_code)
            self.assertContains(es, f'href="/en{ruta}" hreflang="en"', status_code=es.status_code)
            self.assertContains(en, f'href="{ruta}" hreflang="es"', status_code=en.status_code)

    def test_los_enlaces_en_ingles_no_sacan_del_ingles(self):
        for ruta in [*PAGINAS, "/comandante/aminatou-veil-piercer", "/?nombre=aminatou", "/?nombre=zzzz"]:
            html = self.client.get("/en" + ruta).content.decode()
            propios = set(re.findall(r'(?:href|action)="(/[^"]*)"[^>]*>', html))
            fuera = {p for p in propios if not re.match(r"/(en(/|$)|static/)", p)}
            cambio = set(re.findall(r'class="[^"]*cambia-idioma" href="([^"]*)"', html))
            self.assertEqual(fuera - cambio, set(), ruta)

    def test_en_ingles_no_queda_espanol(self):
        for ruta in [*PAGINAS, "/comandante/aminatou-the-fateshifter", "/?nombre=aminatou", "/?nombre=zzzz", "/?colores=G", "/no-existe"]:
            html = self.client.get("/en" + ruta).content.decode()
            html = html.replace("El Atlas del Maná", "").replace("Raúl Guirao Díaz", "").replace("Ver en español", "")
            html = re.sub(r"<script.*?</script>|<svg.*?</svg>", "", html, flags=re.S)
            visible = re.sub(r"<[^>]*>", " ", html)
            visible += " ".join(re.findall(r'(?:aria-label|placeholder|content|data-pista|data-frase|data-falta|alt)="([^"]*)"', html))
            restos = re.findall(r"[^\s]*[áíóúñ¿¡«][^\s]*|\b(?:los|las|una|del|para|con|que|por|tus|sin)\b", visible, re.I)
            self.assertEqual(restos, [], ruta)

    def test_el_idioma_antiguo_de_las_cartas_se_ignora(self):
        consulta = {"colores": "G", "mv": "any", "cantidad": "any", "estilo": "any", "lang": "en"}
        pagina = self.client.get("/", consulta)
        self.assertContains(pagina, '<html lang="es">')
        self.assertContains(pagina, "2 comandantes")
        self.assertNotContains(pagina, "lang=en")

    def test_manda_la_direccion_y_no_el_navegador(self):
        self.assertContains(self.client.get("/", headers={"accept-language": "en"}), '<html lang="es">')

    def test_el_boton_no_lleva_a_otra_web(self):
        self.assertNotContains(self.client.get("/en//otra.web/"), 'href="//otra.web', status_code=404)

    def test_la_api_sigue_igual(self):
        datos = self.client.get("/api/comandantes", {"colores": "G", "mv": "any", "cantidad": "any", "estilo": "any"}).json()
        self.assertIn("Altera Destinos", json.dumps(datos, ensure_ascii=False))
        self.assertEqual(self.client.get("/en/api/filtros").status_code, 404)


class BuscadorEnResultados(TestCase):
    def setUp(self):
        cache.clear()
        importacion.importar_cartas([carta("Aminatou, Veil Piercer")])

    def test_sigue_arriba_con_lo_buscado(self):
        for nombre in ("aminatou", "zzzz"):
            html = self.client.get("/", {"nombre": nombre}).content.decode()
            resultados = html[html.index('<section class="resultados">'):]
            self.assertEqual(resultados.count('class="por-nombre"'), 1)
            self.assertIn(f'value="{nombre}"', resultados)
            for boton in ("Compartir", "Empezar de cero"):
                self.assertIn(boton, resultados)

    def test_tambien_tras_filtrar(self):
        pagina = self.client.get("/", {"colores": "G", "mv": "any", "cantidad": "any", "estilo": "any"})
        for texto in ('class="por-nombre"', "Cambiar filtros", "Compartir", "Empezar de cero"):
            self.assertContains(pagina, texto)
