"""Artes alternativos: importación, API y lo que llega a la página."""

import json
import re
from html import unescape
from unittest import mock

from django.db import DatabaseError
from django.test import TestCase

from comandantes import importacion
from comandantes.artes import contexto
from comandantes.memoria import cache
from comandantes.models import Arte, Carta

from .cartas import carta
from .test_parecidos import ident

WEB = "https://cards.scryfall.io/"


def arte(n, **extra):
    """Una impresión de «Ave» con otra ilustración."""
    datos = {
        "oracle_id": ident(1), "illustration_id": ident(100 + n), "set_name": f"Colección {n}",
        "released_at": f"20{10 + n}-01-01", "image_uris": {"normal": f"{WEB}{n}.jpg"},
    }
    return carta("Ave", **(datos | extra))


class Base(TestCase):
    def setUp(self):
        cache.clear()
        importacion.importar_cartas([arte(0), carta("Sola", oracle_id=ident(2), illustration_id=ident(200))])

    def artes(self, nombre="Ave"):
        c = Carta.objects.get(nombre_en=nombre)
        return contexto("es", [c])["artes"].get(c.pk, [])


class Importacion(Base):
    def test_primero_el_de_siempre_y_luego_los_mas_nuevos(self):
        importacion.importar_artes([arte(0), arte(1), arte(3), arte(2)])
        self.assertEqual([a["coleccion"] for a in self.artes()], ["Colección 0", "Colección 3", "Colección 2", "Colección 1"])
        self.assertEqual(self.artes()[0], {
            "id": ident(100), "imagen": f"{WEB}0.jpg", "dorso": "", "coleccion": "Colección 0", "anio": "2010"})

    def test_con_un_solo_arte_no_hay_nada_que_elegir(self):
        importacion.importar_artes([carta("Sola", oracle_id=ident(2), illustration_id=ident(200))])
        self.assertEqual(self.artes("Sola"), [])

    def test_ni_digitales_ni_repetidos_ni_cartas_ajenas(self):
        ajena = arte(4, oracle_id=ident(99))
        importacion.importar_artes([arte(1), arte(1), arte(2, digital=True), arte(3, illustration_id=None), ajena])
        self.assertEqual(len(self.artes()), 2)

    def test_repetir_no_duplica_y_quita_los_que_ya_no_estan(self):
        importacion.importar_artes([arte(1), arte(2)])
        importacion.importar_artes([arte(1)])
        self.assertEqual(Arte.objects.filter(carta__nombre_en="Ave").count(), 2)

    def test_si_cambia_el_de_siempre_sigue_habiendo_uno(self):
        importacion.importar_artes([arte(0), arte(1)])
        importacion.importar_cartas([arte(1)])
        importacion.importar_artes([arte(0), arte(1)])
        self.assertEqual([a["id"] for a in self.artes()], [ident(101), ident(100)])
        self.assertEqual(Arte.objects.filter(carta__nombre_en="Ave", principal=True).count(), 1)

    def test_dos_caras_y_reversibles(self):
        def cara(n, **extra):
            return {"illustration_id": ident(n), "image_uris": {"normal": f"{WEB}{n}.jpg"}} | extra
        doble = arte(1, image_uris=None, illustration_id=None, card_faces=[cara(301), cara(302)])
        # Una reversible es la misma carta por los dos lados, con dos ilustraciones.
        lados = [cara(303, oracle_id=ident(1)), cara(304, oracle_id=ident(1))]
        reversible = arte(2, image_uris=None, illustration_id=None, oracle_id=None, layout="reversible_card", card_faces=lados)
        importacion.importar_artes([doble, reversible])
        self.assertEqual({(a["id"], a["dorso"]) for a in self.artes()[1:]}, {
            (ident(301), f"{WEB}302.jpg"), (ident(303), ""), (ident(304), "")})


class Salida(Base):
    def setUp(self):
        super().setUp()
        importacion.importar_artes([arte(0), arte(1)])

    def test_la_pagina_los_lleva_solo_si_hay_mas_de_uno(self):
        pagina = self.client.get("/", {"nombre": "ave"}).content.decode()
        datos = json.loads(unescape(re.search(r'data-artes="([^"]*)"', pagina)[1]))
        self.assertEqual([a["id"] for a in datos], [ident(100), ident(101)])
        self.assertNotContains(self.client.get("/", {"nombre": "sola"}), "data-artes=")

    def test_en_resultados_y_parecidos(self):
        filtros = {"colores": "any", "mv": "any", "cantidad": "1", "estilo": "any"}
        self.assertContains(self.client.get("/", filtros), "data-artes=", count=1)
        self.assertContains(self.client.get("/parecidos", {"carta": ident(1)}), "data-artes=")
        cartas = [c for g in self.client.get("/api/comandantes", filtros).json()["resultados"] for c in g["cartas"]]
        self.assertEqual({c["nombre"]: len(c["artes"]) for c in cartas}, {"Ave": 2, "Sola": 0})

    def test_api_para_los_favoritos(self):
        datos = self.client.get("/api/artes", {"cartas": f"{ident(1)},{ident(2)},{ident(3)}"}).json()
        self.assertEqual({k: len(v) for k, v in datos["artes"].items()}, {ident(1): 2})

    def test_api_no_admite_cualquier_cosa(self):
        for mal in ("", "x", "'; drop table", ",".join(ident(n) for n in range(51))):
            self.assertEqual(self.client.get("/api/artes", {"cartas": mal}).status_code, 400, mal[:20])

    def test_una_sola_consulta(self):
        cartas = list(Carta.objects.all())
        with self.assertNumQueries(1):
            contexto("es", cartas)

    def test_sin_la_tabla_las_cartas_salen_igual(self):
        # Al publicar, la web llega unos minutos antes que la migración.
        with mock.patch("comandantes.artes.Arte.objects.filter", side_effect=DatabaseError):
            self.assertContains(self.client.get("/", {"nombre": "ave"}), "Ave")

    def test_todas_las_paginas_con_cartas_cargan_las_flechas(self):
        for url in ("/", "/favoritos", "/parecidos"):
            self.assertContains(self.client.get(url), "comandantes/artes.js", status_code=400 if url == "/parecidos" else 200)
