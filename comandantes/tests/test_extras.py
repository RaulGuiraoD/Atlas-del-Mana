from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from comandantes import importacion
from comandantes.memoria import cache
from comandantes.models import Carta

from .cartas import carta

DOBLE = carta(
    "Frente // Dorso", image_uris=None, color_identity=["W"],
    card_faces=[
        {"name": "Frente", "type_line": "Legendary Creature — Human",
         "image_uris": {"normal": "https://cards.scryfall.io/front.jpg"}},
        {"name": "Dorso", "type_line": "Legendary Creature — Angel",
         "image_uris": {"normal": "https://cards.scryfall.io/back.jpg"}},
    ],
)
TODO = {"colores": "any", "mv": "any", "cantidad": "any", "estilo": "any"}


class Base(TestCase):
    def setUp(self):
        cache.clear()

    def abrir(self, **datos):
        return self.client.get("/", datos)


class DosCaras(Base):
    def test_guarda_el_dorso(self):
        importacion.importar_cartas([DOBLE, carta("Sencilla")])
        self.assertEqual(Carta.objects.get(oracle_id=DOBLE["oracle_id"]).imagen_dorso,
                         "https://cards.scryfall.io/back.jpg")
        self.assertEqual(Carta.objects.get(nombre_en="Sencilla").imagen_dorso, "")

    def test_solo_las_de_dos_caras_se_pueden_girar(self):
        importacion.importar_cartas([DOBLE, carta("Sencilla")])
        self.assertContains(self.abrir(**TODO), 'class="girar"', count=1)


class Sorpresa(Base):
    def setUp(self):
        super().setUp()
        importacion.importar_cartas([carta("Uno"), carta("Dos"), carta("Blanca", color_identity=["W"])])

    def test_sin_marcar_nada_saca_un_comandante(self):
        respuesta = self.abrir(sorpresa="1")
        self.assertEqual(len(respuesta.context["resultados"]), 1)
        self.assertContains(respuesta, "Otra sorpresa")

    def test_respeta_lo_marcado(self):
        for _ in range(5):
            respuesta = self.abrir(sorpresa="1", colores="W")
            self.assertEqual(respuesta.context["resultados"][0]["cartas"][0]["nombre"], "Blanca")


class FiltrosMarcados(Base):
    def setUp(self):
        super().setUp()
        importacion.importar_cartas([carta("Elfo", type_line="Legendary Creature — Elf")])

    def marcados(self, **datos):
        return {m["texto"]: m["quitar"] for m in self.abrir(**datos).context["marcados"]}

    def test_los_resultados_los_muestran(self):
        marcados = self.marcados(**{**TODO, "colores": ["G", "W"], "raza": "elf"})
        self.assertEqual(sorted(marcados), ["Blanco", "Elf", "Verde"])

    def test_quitar_uno_conserva_el_resto(self):
        quitar = self.marcados(**{**TODO, "colores": ["G", "W"], "raza": "elf"})["Blanco"]
        self.assertIn("colores=G", quitar)
        self.assertNotIn("colores=W", quitar)
        self.assertIn("raza=elf", quitar)

    def test_quitar_el_ultimo_obligatorio_lo_deja_en_me_da_igual(self):
        self.assertIn("colores=any", self.marcados(**{**TODO, "colores": "G"})["Verde"])


class ImportacionRapida(Base):
    def test_pocas_consultas_aunque_haya_muchas_cartas(self):
        cartas = [carta(f"C{i}", type_line=f"Legendary Creature — Raza{i}") for i in range(200)]
        importacion.importar_cartas(cartas)
        impresiones = [{"oracle_id": c["oracle_id"], "lang": "es", "released_at": "2021-01-01",
                        "printed_name": "Nombre"} for c in cartas]
        with CaptureQueriesContext(connection) as consultas:
            importacion.importar_cartas(cartas)
            importacion.importar_impresiones(impresiones)
        self.assertLess(len(consultas), 40)
