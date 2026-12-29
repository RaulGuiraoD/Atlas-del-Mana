import gzip
import io
import json
from unittest import mock

from django.core.management import call_command
from django.test import TestCase

from comandantes import combos, importacion, spellbook
from comandantes.models import Carta

from .cartas import carta


def combo(*nombres, da="Infinite damage", identidad="G", legal=True, piezas=0, manda=()):
    return {
        "uses": [{"card": {"oracleId": f"id-{n}"}, "mustBeCommander": n in manda} for n in nombres],
        "requires": [{}] * piezas,
        "produces": [{"feature": {"name": da}}],
        "identity": identidad,
        "legalities": {"commander": legal},
    }


class Puntuar(TestCase):
    def setUp(self):
        importacion.importar_cartas([carta("Lider"), carta("Otra")])

    def elegidos(self, *lista):
        return combos.comandantes(iter(lista))

    def test_cuentan_mas_los_combos_cortos(self):
        self.assertEqual(self.elegidos(*[combo("Lider", "x")] * 4), {"id-Lider"})
        self.assertEqual(self.elegidos(*[combo("Lider", "x")] * 3), set())
        self.assertEqual(self.elegidos(*[combo("Lider", "x", piezas=1)] * 19), set())
        self.assertEqual(self.elegidos(*[combo("Lider", "x", piezas=1)] * 20), {"id-Lider"})
        self.assertEqual(self.elegidos(*[combo("Lider", "x", "y", "z")] * 159), set())
        self.assertEqual(self.elegidos(*[combo("Lider", "x", "y", "z")] * 160), {"id-Lider"})

    def test_lo_que_no_cuenta(self):
        for malo in (
            combo("Lider", "x", identidad="UG"),  # no cabe en sus colores
            combo("Lider", "x", legal=False),
            combo("Lider", "x", da="Tap all creatures opponents control"),
            combo("Lider", "Otra", manda=["Otra"]),  # el comandante tiene que ser la otra
        ):
            self.assertNotIn("id-Lider", self.elegidos(*[malo] * 10))

    def test_ganar_y_piezas_incoloras_cuentan(self):
        self.assertEqual(self.elegidos(*[combo("Lider", "x", da="Win the game", identidad="C")] * 4), {"id-Lider"})
        self.assertEqual(self.elegidos(*[combo("Lider", "x", da="Each opponent loses the game")] * 4), {"id-Lider"})


class Asignar(TestCase):
    def estilos(self, nombre):
        return set(Carta.objects.get(nombre_en=nombre).rasgos.filter(grupo="estilo").values_list("clave", flat=True))

    def test_se_suman_y_las_correcciones_mandan(self):
        importacion.importar_cartas([carta("A"), carta("B"), carta("C")])
        correcciones = {"B": {"quitar": ["combo"]}, "C": {"añadir": ["combo"]}}
        importacion.importar_estilos([], correcciones, {"id-A", "id-B"})
        self.assertEqual([self.estilos(n) for n in "ABC"], [{"combo"}, set(), {"combo"}])

    def test_sin_datos_nuevos_se_conservan(self):
        importacion.importar_cartas([carta("A")])
        importacion.importar_estilos([], {}, {"id-A"})
        importacion.importar_estilos([], {}, None)
        self.assertEqual(self.estilos("A"), {"combo"})
        importacion.importar_estilos([], {}, set())
        self.assertEqual(self.estilos("A"), set())


class Descarga(TestCase):
    def leer(self, datos, bloque=7):
        comprimido = io.BytesIO(gzip.compress(datos))
        with mock.patch("comandantes.spellbook.urlopen", return_value=comprimido), \
                mock.patch("comandantes.spellbook.BLOQUE", bloque):
            return list(spellbook.combos())

    def test_lee_por_trozos(self):
        lista = [{"id": "ñ{]", "uses": [1, 2]}, {"id": "b"}, {"id": "c"}]
        for texto in (json.dumps({"timestamp": "x", "variants": lista, "aliases": [{"id": "z"}]}),
                      json.dumps({"variants": lista}, ensure_ascii=False, separators=(",", ":"))):
            for bloque in (1, 7, 10000):
                self.assertEqual(self.leer(texto.encode(), bloque), lista)

    def test_archivo_cortado_o_distinto(self):
        for malo in (b'{"variants": [{"id": 1}, {"id"', b'{"otra": []}'):
            with self.assertRaises(ValueError):
                self.leer(malo)


class Comando(TestCase):
    INDICE = {n: ("f", n) for n in ("oracle_cards", "all_cards", "oracle_tags", "unique_artwork")}

    def actualizar(self, **red):
        archivos = {"oracle_cards": [carta("Lider")]}
        with mock.patch("comandantes.estilos.correcciones", lambda: {}), \
                mock.patch("comandantes.scryfall.catalogo", return_value=set()), \
                mock.patch("comandantes.scryfall.indice", return_value=self.INDICE), \
                mock.patch("comandantes.scryfall.cartas", side_effect=lambda url: iter(archivos.get(url, []))), \
                mock.patch("comandantes.spellbook.combos", **red):
            call_command("actualizar_cartas", forzar=True, verbosity=0)
        return Carta.objects.filter(rasgos__clave="combo").count()

    def test_si_spellbook_falla_lo_demas_sigue(self):
        self.assertEqual(self.actualizar(return_value=[combo("Lider", "x")] * 4), 1)
        self.assertEqual(self.actualizar(side_effect=OSError("caído")), 1)
        self.assertEqual(self.actualizar(return_value=[]), 1)
