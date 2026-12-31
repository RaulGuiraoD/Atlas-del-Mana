from pathlib import Path

from django.conf import settings
from django.test import TestCase

from comandantes import importacion
from comandantes.memoria import cache
from comandantes.motivos import distintivos

from .cartas import carta

CSS = Path(settings.BASE_DIR) / "comandantes/static/comandantes/css"
TODO = {"colores": "any", "mv": "any", "cantidad": "1", "estilo": "any"}


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        partner = {"oracle_text": "Partner", "keywords": ["Partner"], "color_identity": ["R"]}
        importacion.importar_cartas([
            carta("Abeja", color_identity=["B", "G"], cmc=3.0),
            carta("Zorro", color_identity=["B", "G"], cmc=4.0),
            carta("Ana", **partner), carta("Bea", **partner),
        ])
        importacion.calcular_parejas()

    def setUp(self):
        cache.clear()

    def abrir(self, **datos):
        return self.client.get("/", TODO | datos)


class FiltrosJuntos(Base):
    """Una dirección escrita como en la API (colores=BG) vale igual que las casillas."""

    def test_salen_marcados_y_se_quitan_de_uno_en_uno(self):
        respuesta = self.abrir(colores="BG", mv="3,4")
        marcados = {m["texto"]: m["quitar"] for m in respuesta.context["marcados"]}
        self.assertEqual(set(marcados), {"Negro", "Verde", "Valor de maná: 3", "Valor de maná: 4", "Uno o dos comandantes: Uno"})
        self.assertIn("colores=G", marcados["Negro"])
        self.assertNotIn("colores=B", marcados["Negro"])

    def test_al_cambiar_filtros_las_casillas_estan_marcadas(self):
        colores = next(f for f in self.abrir(colores="BG", editar="1").context["obligatorios"] if f["clave"] == "colores")
        self.assertEqual(colores["marcados"], ["B", "G"])


class SalePor(Base):
    def motivos(self, **datos):
        return {r["cartas"][0]["nombre"]: r["motivos"] for r in self.abrir(**datos).context["resultados"]}

    def test_calla_lo_que_cumplen_todas(self):
        self.assertEqual(self.motivos(colores="BG", mv="3,4"), {"Abeja": ["Valor de maná 3"], "Zorro": ["Valor de maná 4"]})

    def test_si_no_distingue_nada_no_sale(self):
        self.assertNotContains(self.abrir(colores="BG"), "Sale por")

    def test_con_una_sola_carta_se_dice_todo(self):
        self.assertEqual(self.motivos(colores="BG", mv="3"), {"Abeja": ["Golgari", "Valor de maná 3"]})

    def test_el_precio_se_dice_siempre(self):
        self.assertEqual(distintivos([["Golgari", "≈ 1,00 €"], ["Golgari", "≈ 1,00 €"]]), [["≈ 1,00 €"], ["≈ 1,00 €"]])

    def test_la_api_no_cambia(self):
        datos = self.client.get("/api/comandantes", TODO | {"colores": "BG"}).json()
        self.assertEqual(datos["resultados"][0]["motivos"], ["Golgari"])


class Botones(Base):
    def test_lo_primero_es_nuestra_pagina(self):
        pagina = self.abrir(colores="BG", mv="3").content.decode()
        self.assertIn('class="ver-comandante" href="/comandante/abeja"', pagina)
        self.assertLess(pagina.index("ver-comandante"), pagina.index("ver-parecidos"))
        self.assertLess(pagina.index("ver-parecidos"), pagina.index('class="edhrec"'))

    def test_en_una_pareja_uno_por_carta(self):
        pagina = self.abrir(colores="R", cantidad="2").content.decode()
        self.assertEqual(pagina.count('class="ver-comandante"'), 2)

    def test_en_su_propia_pagina_no_sale(self):
        self.assertNotContains(self.client.get("/comandante/abeja"), "ver-comandante")


class CabeceraDelGlosario(TestCase):
    def test_el_idioma_no_pisa_el_buscador(self):
        # El hueco que deja el buscador cuenta con el idioma en vertical.
        self.assertIn(".idiomas { flex-direction: column", (CSS / "glosario.css").read_text(encoding="utf-8"))
