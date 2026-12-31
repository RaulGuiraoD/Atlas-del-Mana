from django.test import TestCase

from comandantes import importacion
from comandantes.memoria import cache

from .cartas import carta

PAGINAS = ("/", "/partida", "/glosario", "/cuestionario")


class Base(TestCase):
    def setUp(self):
        cache.clear()
        importacion.importar_cartas([carta("Ave Sabia", oracle_text="Vuela.\nRoba una carta.", power="2", toughness="3")])
        importacion.importar_estilos([], {"Ave Sabia": {"añadir": ["voltron"]}})

    def pagina(self, url, datos=None):
        return self.client.get(url, datos).content.decode()


class Comunes(Base):
    def test_titulo_y_logo_llevan_al_inicio(self):
        for url in PAGINAS:
            pagina = self.pagina(url)
            self.assertIn('<h1><a href="/">El Atlas del Maná</a></h1>', pagina, url)
            self.assertIn('class="logo-enlace" href="/"', pagina, url)

    def test_misma_cabecera_en_las_paginas_interiores(self):
        for ruta in ("/partida", "/cedh", "/glosario", "/cuestionario", "/favoritos", "/sugerencias", "/nada", "/comandante/ave-sabia", "/parecidos?carta=id-Ave Sabia"):
            with self.subTest(ruta):
                cabecera = self.client.get(ruta).content.decode().split("</header>")[0]
                for parte in ('class="boton suave volver"', 'href="/partida"', 'href="/glosario"', 'href="/favoritos"', "data-abre-estanteria"):
                    self.assertIn(parte, cabecera)

    def test_la_pagina_en_la_que_estas_va_marcada(self):
        for ruta in ("/partida", "/glosario", "/favoritos"):
            self.assertRegex(self.pagina(ruta), f'href="{ruta}" aria-current="page"')
        self.assertNotIn("aria-current", self.pagina("/comandante/ave-sabia").split("</header>")[0])

    def test_desde_un_comandante_se_busca_otro(self):
        pagina = self.pagina("/comandante/ave-sabia")
        self.assertIn('name="nombre" value=""', pagina)
        self.assertIn("comandantes/desplegable.js", pagina)

    def test_el_nombre_va_antes_que_la_carta(self):
        pagina = self.pagina("/comandante/ave-sabia")
        self.assertLess(pagina.index('class="nombre-carta"'), pagina.index('class="cartas una"'))

    def test_la_partida_se_explica_antes_de_empezar(self):
        principal = self.pagina("/partida").split("</header>")[1]
        self.assertIn("el azar decide con cuál juega cada uno", principal)
        self.assertIn('class="abanico"', principal)

    def test_pie_legal_en_todas(self):
        for url in PAGINAS:
            pagina = self.pagina(url)
            self.assertIn('class="pie"', pagina, url)
            self.assertIn("Sin relación con ellos ni con EDHREC", pagina, url)

    def test_se_permite_el_dorso_de_las_cartas(self):
        politica = self.client.get("/partida").headers["Content-Security-Policy"]
        self.assertIn("https://backs.scryfall.io", politica)


class Portada(Base):
    def test_los_obligatorios_llevan_asterisco(self):
        pagina = self.pagina("/")
        self.assertEqual(pagina.count('class="obligatorio"'), 4)
        self.assertNotIn("falta", pagina.split('<main id="vista">')[1].split("</main>")[0].lower())

    def test_se_marca_lo_que_falta(self):
        pagina = self.pagina("/", {"colores": "G", "mv": "any"})
        self.assertEqual(pagina.count('data-obligatorio="cantidad" class="falta"'), 1)
        self.assertEqual(pagina.count('data-obligatorio="estilo" class="falta"'), 1)
        self.assertNotIn('data-obligatorio="mv" class="falta"', pagina)

    def test_los_botones_explican_adonde_llevan(self):
        self.assertEqual(self.pagina("/").count('role="tooltip"'), 2)

    def test_el_cuestionario_es_un_boton(self):
        self.assertIn('class="boton suave" href="/cuestionario"', self.pagina("/"))


class FichaPorNombre(Base):
    def test_muestra_texto_y_caracteristicas(self):
        pagina = self.pagina("/", {"nombre": "sabia"})
        for trozo in ("Vuela.<br>Roba una carta.", "Criatura legendaria", "Valor de maná", "2/3", "Rara", "Voltron"):
            self.assertIn(trozo, pagina)


class Simbolos(TestCase):
    def test_los_simbolos_se_ven_y_el_texto_va_escapado(self):
        from comandantes.ficha import con_simbolos

        html = con_simbolos("{T}: Añade {G} o {2}. <b>\nFin")
        for trozo in ('class="mana mana-G"', "⟳", '<b class="simbolo">2</b>', "&lt;b&gt;<br>Fin"):
            self.assertIn(trozo, html)
