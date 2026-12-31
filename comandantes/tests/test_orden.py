from django.test import TestCase

from comandantes import importacion
from comandantes.colores import nombre_colores
from comandantes.memoria import cache

from .cartas import carta


class NombresDeColores(TestCase):
    def test_combinaciones(self):
        self.assertEqual(nombre_colores("R"), "Mono-Rojo")
        self.assertEqual(nombre_colores("RU"), "Izzet")
        self.assertEqual(nombre_colores("WUR"), "Jeskai")
        self.assertEqual(nombre_colores(""), "Incoloro")
        self.assertEqual(nombre_colores("WUBRG"), "Cinco colores")
        self.assertEqual(nombre_colores("R", "en"), "Mono-Red")


class OrdenYMotivos(TestCase):
    def setUp(self):
        cache.clear()

    @classmethod
    def setUpTestData(cls):
        importacion.importar_cartas([
            carta("Abeja", color_identity=["W"], cmc=5.0),
            carta("Zorro", color_identity=["W"], cmc=5.0),
            carta("Oso", color_identity=["W"], cmc=5.0),
        ])
        importacion.importar_estilos([], {
            "Abeja": {"añadir": ["voltron", "tokens", "aggro"]},
            "Zorro": {"añadir": ["voltron", "tokens"]},
            "Oso": {"añadir": ["voltron"]},
        })

    def buscar(self, **filtros):
        params = {"colores": "W", "mv": "5", "cantidad": "1", "estilo": "voltron", **filtros}
        return self.client.get("/api/comandantes", params).json()["resultados"]

    def nombres(self, resultados):
        return [r["cartas"][0]["nombre_en"] for r in resultados]

    def test_primero_los_mas_centrados_en_el_estilo(self):
        self.assertEqual(self.nombres(self.buscar()), ["Oso", "Zorro", "Abeja"])

    def test_primero_los_que_cumplen_mas_cosas_marcadas(self):
        self.assertEqual(self.nombres(self.buscar(estilo="voltron,tokens")), ["Zorro", "Abeja", "Oso"])

    def test_explica_por_que_sale(self):
        motivos = self.buscar(estilo="voltron,aggro")[0]["motivos"]
        self.assertEqual(motivos, ["Mono-Blanco", "Valor de maná 5", "Voltron", "Aggro"])

    def test_solo_explica_lo_que_cumple(self):
        oso = [r for r in self.buscar(estilo="voltron,tokens") if r["cartas"][0]["nombre_en"] == "Oso"][0]
        self.assertNotIn("Tokens", oso["motivos"])

    def test_la_web_muestra_los_motivos(self):
        respuesta = self.client.get("/", {"colores": "W", "mv": "5", "cantidad": "1", "estilo": ["voltron", "aggro"]})
        self.assertContains(respuesta, "Sale por")
        self.assertEqual(respuesta.context["resultados"][0]["motivos"], ["Aggro"])


class ParejasRepetidas(TestCase):
    """Una carta con muchas parejas posibles no puede llenar los primeros resultados."""

    @classmethod
    def setUpTestData(cls):
        partner = {"oracle_text": "Partner", "keywords": ["Partner"], "color_identity": ["W"]}
        importacion.importar_cartas([carta(n, **partner) for n in ("Ana", "Bea", "Cid", "Dan", "Eva")]
                                    + [carta("Zoe", color_identity=["W"])])
        importacion.importar_estilos([], {"Ana": {"añadir": ["voltron", "aggro"]}, "Bea": {"añadir": ["voltron"]},
                                          "Zoe": {"añadir": ["voltron"]}})
        importacion.calcular_parejas()

    def setUp(self):
        cache.clear()
        params = {"colores": "any", "mv": "any", "cantidad": "any", "estilo": "voltron"}
        datos = self.client.get("/api/comandantes", params).json()
        self.total = datos["total"]
        self.filas = [tuple(c["nombre_en"] for c in r["cartas"]) for r in datos["resultados"]]

    def test_la_pareja_sin_estilo_no_adelanta(self):
        self.assertEqual(set(self.filas[:2]), {("Bea",), ("Zoe",)})

    def test_las_repeticiones_van_detras(self):
        self.assertEqual(self.filas[2], ("Ana",))
        self.assertEqual(len(self.filas), len(set(self.filas)))
        self.assertEqual(len(self.filas), self.total)
