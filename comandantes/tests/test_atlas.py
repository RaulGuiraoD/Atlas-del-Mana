import re

from django.contrib.staticfiles import finders
from django.test import TestCase

from comandantes import importacion
from comandantes.estilos import ESTILOS
from comandantes.memoria import cache

from .cartas import carta


class Base(TestCase):
    def setUp(self):
        cache.clear()
        importacion.importar_cartas([
            carta("Ave", keywords=["Flying"], oracle_text="Partner", type_line="Legendary Creature — Bird"),
        ])

    def html(self, ruta, **datos):
        return self.client.get(ruta, datos).content.decode()


class Identidad(Base):
    def test_nombre_y_subtitulo(self):
        for ruta, subtitulo in (("/", "Compendio de Commander"), ("/glosario", "Enciclopedia")):
            pagina = self.html(ruta)
            self.assertIn("El Atlas del Maná", pagina)
            self.assertIn(subtitulo, pagina)
            self.assertNotIn("Buscador de comandantes", pagina)

    def test_hojas_de_estilo_por_responsabilidad(self):
        for ruta, hoja in (("/", "buscador"), ("/glosario", "glosario")):
            pagina = self.html(ruta)
            for nombre in ("base", hoja):
                self.assertIn(f"comandantes/css/{nombre}.css", pagina)
                self.assertIsNotNone(finders.find(f"comandantes/css/{nombre}.css"))


class Laminas(Base):
    def test_los_estilos_van_en_rejilla_con_todos(self):
        pagina = self.html("/")
        rejilla = pagina[pagina.index('class="estilos"'):pagina.index("Si quieres afinar")]
        self.assertNotIn("carrusel", rejilla)
        self.assertEqual(len(re.findall(r'name="estilo"', rejilla)), len(ESTILOS) + 1)
        self.assertIn("Buscar estilo", rejilla)


class Enciclopedia(Base):
    def test_orden_de_los_capitulos(self):
        secciones = self.client.get("/glosario").context["secciones"]
        self.assertEqual(secciones[0]["clave"], "estilo")
        self.assertEqual(secciones[-1]["clave"], "pareja")

    def test_cada_capitulo_dice_que_clasifica(self):
        pagina = self.html("/glosario")
        for lema in ("Cómo se juega", "Rasgos de la carta", "Cómo se emparejan"):
            self.assertIn(lema, pagina)


class Navegacion(Base):
    def test_el_glosario_se_abre_en_la_misma_pestana(self):
        pagina = self.html("/")
        enlace = re.search(r'<a class="boton-glosario"[^>]*>', pagina).group()
        self.assertNotIn("target", enlace)
