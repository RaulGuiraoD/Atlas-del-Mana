import re
from xml.etree import ElementTree

from django.test import TestCase

from comandantes import importacion
from comandantes.memoria import cache
from comandantes.models import Carta, Popularidad

from .cartas import carta

PAGINAS = ("/", "/glosario", "/cedh", "/cuestionario", "/partida", "/guia", "/guia/comandantes", "/guia/jugar", "/guia/glosario", "/guia/tuyo", "/sugerencias", "/privacidad", "/cookies", "/condiciones")


class Buscadores(TestCase):
    def setUp(self):
        cache.clear()

    def pagina(self, ruta):
        return self.client.get(ruta).content.decode()

    def test_cada_pagina_tiene_su_descripcion(self):
        vistas = set()
        for ruta in PAGINAS:
            pagina = self.pagina(ruta)
            descripcion = re.search(r'<meta name="description" content="([^"]+)">', pagina)[1]
            self.assertTrue(50 <= len(descripcion) <= 160, (ruta, len(descripcion)))
            self.assertIn(f'<link rel="canonical" href="http://testserver{ruta}">', pagina)
            self.assertIn('property="og:image" content="http://testserver/static/comandantes/logo/compartir.png"', pagina)
            self.assertNotIn("noindex", pagina, ruta)
            vistas.add(descripcion)
        self.assertEqual(len(vistas), len(PAGINAS))

    def test_no_se_indexan_las_busquedas_ni_lo_personal(self):
        for ruta in ("/?nombre=ana", "/?colores=any&mv=any&cantidad=any&estilo=any", "/?colores=any", "/favoritos", "/parecidos?carta=x"):
            self.assertIn('<meta name="robots" content="noindex">', self.pagina(ruta), ruta)

    def test_robots(self):
        respuesta = self.client.get("/robots.txt")
        self.assertEqual(respuesta["Content-Type"], "text/plain; charset=utf-8")
        texto = respuesta.content.decode()
        for linea in ("Disallow: /admin/", "Disallow: /api/", "Sitemap: http://testserver/sitemap.xml"):
            self.assertIn(linea, texto)

    def rutas_del_mapa(self):
        respuesta = self.client.get("/sitemap.xml")
        self.assertTrue(respuesta["Content-Type"].startswith("application/xml"))
        return [nodo.text.removeprefix("http://testserver") for nodo in ElementTree.fromstring(respuesta.content).iter() if nodo.tag.endswith("loc")]

    def test_mapa_del_sitio(self):
        self.assertEqual(self.rutas_del_mapa(), [i + r for r in PAGINAS if r != "/cedh" for i in ("", "/en")])
        importacion.importar_cartas([carta("Ana")])
        Popularidad.objects.create(puesto=1, primera=Carta.objects.get(), mazos=3)
        cache.clear()
        self.assertEqual(set(self.rutas_del_mapa()), {i + r for r in (*PAGINAS, "/comandante/ana") for i in ("", "/en")})

    def test_icono(self):
        self.assertRedirects(self.client.get("/favicon.ico"), "/static/comandantes/logo/icono.png", 301, fetch_redirect_response=False)
