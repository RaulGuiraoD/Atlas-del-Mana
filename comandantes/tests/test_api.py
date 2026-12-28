from django.test import TestCase

from comandantes import importacion

from .cartas import carta


class Buscar(TestCase):
    @classmethod
    def setUpTestData(cls):
        importacion.importar_cartas([
            carta("Verde", cmc=2.0),
            carta("Golgari", color_identity=["B", "G"], cmc=4.0),
            carta("Prohibida", legalities={"commander": "banned"}),
            carta("A", oracle_text="Partner", color_identity=["B"], cmc=7.0),
            carta("B", oracle_text="Partner", color_identity=["G"], cmc=3.0),
        ])
        importacion.calcular_parejas()

    def buscar(self, **filtros):
        params = {"colores": "BG", "mv": "any", "cantidad": "1", "estilo": "any", **filtros}
        return self.client.get("/api/comandantes", params)

    def nombres(self, respuesta):
        return sorted("+".join(sorted(c["nombre_en"] for c in r["cartas"])) for r in respuesta.json()["resultados"])

    def test_colores_exactos(self):
        self.assertEqual(self.nombres(self.buscar()), ["Golgari"])

    def test_como_mucho_estos_colores(self):
        self.assertEqual(self.nombres(self.buscar(exacto="0")), ["A", "B", "Golgari", "Verde"])

    def test_parejas_suman_colores(self):
        self.assertEqual(self.nombres(self.buscar(cantidad="2")), ["A+B"])

    def test_cualquier_cantidad(self):
        self.assertEqual(self.nombres(self.buscar(cantidad="any")), ["A+B", "Golgari"])

    def test_valor_de_mana(self):
        self.assertEqual(self.nombres(self.buscar(colores="any", mv="1-2,6+")), ["A", "Verde"])

    def test_obligatorios(self):
        self.assertEqual(self.client.get("/api/comandantes", {"colores": "G"}).status_code, 400)

    def test_rechaza_valores_fuera_de_la_lista(self):
        for malo in ({"colores": "X'; DROP TABLE"}, {"mv": "9"}, {"cantidad": "3"}, {"pagina": "-1"}, {"lang": "fr"}):
            with self.subTest(malo=malo):
                self.assertEqual(self.buscar(**malo).status_code, 400)

    def test_solo_lectura(self):
        self.assertEqual(self.client.post("/api/comandantes").status_code, 405)
