import io
import json
from unittest import mock

from django.core.management import CommandError, call_command
from django.test import TestCase

from comandantes import importacion, popularidad, topdeck
from comandantes.memoria import cache
from comandantes.models import Popularidad

from .cartas import carta


def torneo(*mazos, **extra):
    return {"TID": "t", "standings": [{"leader": m, "wins": 1} if m else {"wins": 0} for m in mazos], **extra}


class Base(TestCase):
    def setUp(self):
        cache.clear()
        importacion.importar_cartas([
            carta("Ana"), carta("Berto"), carta("Cosme"),
            carta("Dora // Dora Furiosa"),
            carta("Eva", keywords=["Partner"], oracle_text="Partner"),
            carta("Fito", keywords=["Partner"], oracle_text="Partner"),
            carta("Vetado", legalities={"commander": "banned"}),
        ])
        importacion.calcular_parejas()

    def importar(self):
        return popularidad.importar([
            torneo("Ana", "Ana", "Ana", "Eva / Fito", "Eva / Fito", "Dora", None),
            torneo("Berto", "Desconocido", "Vetado", "Ana / Berto"),
            torneo("Cosme", "Cosme", isTeamEvent=True),
        ])

    def buscar(self, **extra):
        datos = {"colores": "any", "mv": "any", "cantidad": "any", "estilo": "any"} | extra
        return self.client.get("/api/comandantes", datos)

    def nombres(self, **extra):
        return ["+".join(sorted(c["nombre_en"] for c in r["cartas"])) for r in self.buscar(**extra).json()["resultados"]]


class Importar(Base):
    def test_cuenta_mazos_y_ordena(self):
        self.assertEqual(self.importar(), 4)
        filas = [(p.puesto, p.primera.nombre_en, p.segunda and p.segunda.nombre_en, p.mazos)
                 for p in Popularidad.objects.all()]
        self.assertEqual(filas, [
            (1, "Ana", None, 3), (2, "Eva", "Fito", 2), (3, "Berto", None, 1), (4, "Dora // Dora Furiosa", None, 1),
        ])

    def test_repetir_sustituye(self):
        self.importar()
        self.importar()
        self.assertEqual(Popularidad.objects.count(), 4)

    def test_sin_resultados_conserva_lo_anterior(self):
        self.importar()
        with self.assertRaises(ValueError):
            popularidad.importar([])
        self.assertEqual(Popularidad.objects.count(), 4)


class Filtro(Base):
    def test_no_sale_sin_datos(self):
        claves = [f["clave"] for f in self.client.get("/api/filtros").json()["filtros"]]
        self.assertNotIn("popularidad", claves)
        self.importar()
        claves = [f["clave"] for f in self.client.get("/api/filtros").json()["filtros"]]
        self.assertEqual(claves.index("popularidad"), claves.index("game_changer") + 1)

    def test_por_tramos_y_en_orden(self):
        self.importar()
        with mock.patch.dict(popularidad.TRAMOS, {"muy": (1, 2), "bastante": (3, 3), "poco": (4, None)}):
            self.assertEqual(self.nombres(popularidad="muy"), ["Ana", "Eva+Fito"])
            self.assertEqual(self.nombres(popularidad="bastante,poco"), ["Berto", "Dora // Dora Furiosa"])
            self.assertEqual(self.nombres(popularidad="muy", cantidad="1"), ["Ana"])
            self.assertEqual(self.nombres(popularidad="nada"), ["Cosme", "Eva", "Fito"])

    def test_valor_no_admitido(self):
        self.assertEqual(self.buscar(popularidad="x").status_code, 400)

    def test_motivo(self):
        self.importar()
        self.assertIn("Puesto 1 en torneos", self.buscar(popularidad="muy").json()["resultados"][0]["motivos"])


class Pagina(Base):
    def test_lista_y_credito(self):
        self.importar()
        respuesta = self.client.get("/cedh")
        self.assertContains(respuesta, "Nº 1")
        self.assertContains(respuesta, "3 mazos")
        self.assertContains(respuesta, "1 mazo<")
        self.assertContains(respuesta, 'href="https://topdeck.gg"')

    def test_solos_y_parejas_por_separado_y_en_orden(self):
        self.importar()
        puestos = lambda **ver: [r["torneos"].puesto for r in self.client.get("/cedh", ver).context["resultados"]]
        self.assertEqual(puestos(), [1, 3, 4])
        self.assertEqual(puestos(ver="parejas"), [2])
        self.assertEqual(puestos(ver="x"), [1, 3, 4])

    def test_la_pestana_se_conserva_al_pasar_de_pagina(self):
        self.importar()
        with mock.patch("comandantes.paginas.POR_PAGINA", 1):
            self.assertContains(self.client.get("/cedh"), 'href="?ver=solos&amp;pagina=2"')
        self.assertContains(self.client.get("/cedh?ver=parejas"), 'href="/cedh?ver=parejas" aria-current="page"')

    def test_sin_datos(self):
        self.assertContains(self.client.get("/cedh"), "Todavía no hay datos")
        self.assertNotContains(self.client.get("/"), 'href="/cedh"')
        self.importar()
        self.assertContains(self.client.get("/"), 'href="/cedh"')

    def test_pagina_rara(self):
        self.importar()
        for pagina in ("0", "x", "999", "-1"):
            self.assertEqual(self.client.get("/cedh", {"pagina": pagina}).status_code, 200)


class Descarga(TestCase):
    def test_pide_solo_lo_necesario(self):
        pedidos = []

        def abrir(peticion, timeout):
            pedidos.append(peticion)
            return io.BytesIO(json.dumps([torneo("Ana")]).encode())

        with mock.patch("comandantes.topdeck.urlopen", abrir), mock.patch("comandantes.topdeck.sleep"):
            self.assertEqual(len(list(topdeck.torneos("clave", dias=60))), 2)
        cuerpo = json.loads(pedidos[0].data)
        self.assertEqual(cuerpo["columns"], ["wins"])  # ni nombres, ni identificadores, ni listas
        self.assertEqual(cuerpo["format"], "EDH")
        self.assertEqual(cuerpo["end"] + 1, json.loads(pedidos[1].data)["start"])

    def test_sin_clave_no_hace_nada(self):
        with mock.patch.dict("os.environ", {"TOPDECK_API_KEY": ""}), mock.patch("comandantes.topdeck.urlopen") as red:
            call_command("actualizar_torneos", verbosity=0)
        red.assert_not_called()

    def test_sin_torneos_avisa(self):
        with mock.patch.dict("os.environ", {"TOPDECK_API_KEY": "x"}), \
                mock.patch("comandantes.topdeck.torneos", return_value=[]), self.assertRaises(CommandError):
            call_command("actualizar_torneos", verbosity=0)
