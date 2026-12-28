from django.test import TestCase

from comandantes import importacion
from comandantes.models import Carta

from .cartas import carta


def impresion(nombre, **extra):
    base = {"oracle_id": f"id-{nombre}", "lang": "en", "games": ["paper"], "rarity": "rare",
            "set": "tst", "set_name": "Prueba", "released_at": "2020-01-01"}
    return {**base, **extra}


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        importacion.importar_cartas([
            carta("Elfo", type_line="Legendary Creature — Elf", keywords=["Flying"], power="2", toughness="2"),
            carta("Mago", type_line="Legendary Creature — Human Wizard", keywords=["Haste"],
                  game_changer=True, power="5", toughness="5"),
            carta("A", type_line="Legendary Creature — Elf", oracle_text="Partner"),
            carta("B", oracle_text="Partner", keywords=["Haste"]),
        ])
        importacion.importar_impresiones([
            impresion("Elfo", rarity="uncommon"),
            impresion("Mago", set="otra", set_name="Otra", released_at="2024-03-01",
                      promo_types=["universesbeyond"]),
            impresion("A"),
            impresion("B"),
            impresion("Par", lang="es", type_line="Creature — Human Wizard", printed_type_line="Criatura — Hechicero humano"),
            # No es comandante, pero enseña cómo se imprime la raza.
            impresion("Aprendiz", lang="es", type_line="Creature — Wizard", printed_type_line="Criatura — Hechicero"),
            impresion("Elfo", lang="es", type_line="Legendary Creature — Elf",
                      printed_type_line="Criatura legendaria — Elfo", printed_name="Elfo", released_at="2021-01-01"),
        ])
        importacion.calcular_parejas()

    def nombres(self, **filtros):
        params = {"colores": "any", "mv": "any", "cantidad": "any", "estilo": "any", **filtros}
        respuesta = self.client.get("/api/comandantes", params)
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        return sorted("+".join(sorted(c["nombre_en"] for c in r["cartas"])) for r in respuesta.json()["resultados"])


class Filtrar(Base):
    def test_raza_en_parejas_basta_con_una(self):
        self.assertEqual(self.nombres(raza="elf"), ["A", "A+B", "Elfo"])

    def test_varios_valores_suman_y_varios_filtros_restringen(self):
        self.assertEqual(self.nombres(habilidad="flying,haste"), ["A+B", "B", "Elfo", "Mago"])
        self.assertEqual(self.nombres(habilidad="haste", raza="wizard"), ["Mago"])

    def test_tipo_de_pareja_quita_los_sueltos(self):
        self.assertEqual(self.nombres(pareja="partner"), ["A+B"])

    def test_rareza_coleccion_anio_y_universo(self):
        self.assertEqual(self.nombres(rareza="uncommon"), ["Elfo"])
        self.assertEqual(self.nombres(coleccion="otra"), ["Mago"])
        self.assertEqual(self.nombres(anio="2024"), ["Mago"])
        self.assertEqual(self.nombres(universo="ub"), ["Mago"])

    def test_fuerza_y_game_changer(self):
        self.assertEqual(self.nombres(fuerza="5-6"), ["Mago"])
        self.assertEqual(self.nombres(game_changer="1"), ["Mago"])
        self.assertEqual(self.nombres(game_changer="0"), ["A", "A+B", "B", "Elfo"])

    def test_rechaza_valores_desconocidos(self):
        for filtro in ("raza", "habilidad", "mecanica", "estilo", "tipo", "rareza", "coleccion", "pareja", "game_changer"):
            with self.subTest(filtro=filtro):
                params = {"colores": "any", "mv": "any", "cantidad": "any", "estilo": "any", filtro: "nada'--"}
                self.assertEqual(self.client.get("/api/comandantes", params).status_code, 400)

    def test_reimportar_no_duplica_rasgos(self):
        importacion.importar_cartas([carta("Elfo", type_line="Legendary Creature — Goblin")])
        claves = set(Carta.objects.get(nombre_en="Elfo").rasgos.filter(grupo="raza").values_list("clave", flat=True))
        self.assertEqual(claves, {"goblin"})


class ListaDeFiltros(Base):
    def test_en_orden_y_con_opciones(self):
        filtros = self.client.get("/api/filtros").json()["filtros"]
        self.assertEqual(
            [f["clave"] for f in filtros],
            ["colores", "mv", "cantidad", "pareja", "raza", "habilidad", "mecanica", "estilo", "tipo",
             "rareza", "fuerza", "resistencia", "game_changer", "universo", "coleccion", "anio"],
        )
        self.assertEqual([f["clave"] for f in filtros if f["obligatorio"]], ["colores", "mv", "cantidad", "estilo"])

    def test_razas_con_el_nombre_impreso(self):
        def raza(lang):
            filtros = self.client.get("/api/filtros", {"lang": lang}).json()["filtros"]
            return {o["valor"]: o["nombre"] for f in filtros if f["clave"] == "raza" for o in f["opciones"]}

        self.assertEqual(raza("es")["elf"], "Elfo")
        self.assertEqual(raza("en")["elf"], "Elf")
        self.assertEqual(raza("es")["wizard"], "Hechicero")
        self.assertEqual(raza("es")["human"], "Humano")


class NombresImpresos(TestCase):
    def test_el_nombre_de_la_habilidad_sale_de_las_cartas(self):
        catalogos = {"habilidad": {"Annihilator"}, "mecanica": set()}
        importacion.importar_cartas(
            [carta("Titan", keywords=["Annihilator"], oracle_text="Annihilator 2")], catalogos
        )
        importacion.importar_impresiones([
            impresion("Titan", lang="es", oracle_text="Annihilator 2 (Texto.)",
                      printed_text="Aniquilador 2 (Texto.)", printed_name="Titán"),
        ])
        self.assertEqual(Carta.objects.get().rasgos.get(grupo="habilidad").nombre_es, "Aniquilador")
