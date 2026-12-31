"""Precio de cada comandante y filtro de presupuesto."""

from datetime import timedelta
from unittest import mock

from django.core.management import CommandError, call_command
from django.test import TestCase
from django.utils import timezone

from comandantes import importacion, precios
from comandantes.memoria import cache
from comandantes.models import Importacion, Precio

from .cartas import carta

TODO = {"colores": "any", "mv": "any", "cantidad": "any", "estilo": "any"}


def impresion(nombre, eur=None, foil=None, **extra):
    return carta(nombre, prices={"eur": eur, "eur_foil": foil, "usd": "0.01"}, **{"cardmarket_id": 7} | extra)


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        importacion.importar_cartas([
            carta("Ana"), carta("Berto"), carta("Cosme"),
            carta("Eva", keywords=["Partner"], oracle_text="Partner"),
            carta("Fito", keywords=["Partner"], oracle_text="Partner"),
        ])
        importacion.calcular_parejas()

    def setUp(self):
        cache.clear()

    def importar(self, dias=0):
        precios.importar([
            impresion("Ana", "3.00"), impresion("Ana", "0.50", cardmarket_id=9), impresion("Ana", "0.90"),
            impresion("Berto", None, "1234.50"),
            impresion("Eva", "0.60"), impresion("Fito", "0.70"),
            impresion("Desconocida", "1.00"),
        ])
        fecha = timezone.localdate() - timedelta(days=dias)
        Importacion.objects.update_or_create(archivo="precios", defaults={"fecha": fecha.isoformat()})

    def nombres(self, valor):
        pagina = self.client.get("/", TODO | {"presupuesto": valor})
        return {"+".join(sorted(c["nombre_en"] for c in r["cartas"])) for r in pagina.context["resultados"]}


class Importar(Base):
    def test_se_queda_con_la_mas_barata(self):
        self.importar()
        self.assertEqual({p.carta.nombre_en: (str(p.euros), p.cardmarket) for p in Precio.objects.all()}, {
            "Ana": ("0.50", 9), "Berto": ("1234.50", 7), "Eva": ("0.60", 7), "Fito": ("0.70", 7)})

    def test_no_cuentan_las_que_no_se_pueden_jugar(self):
        precios.importar([
            impresion("Ana", "5.00"), impresion("Ana", "0.10", oversized=True), impresion("Ana", "0.10", digital=True),
            impresion("Ana", "0.10", border_color="gold"), impresion("Ana", "0.10", set_type="memorabilia"),
        ])
        self.assertEqual(str(Precio.objects.get().euros), "5.00")

    def test_sin_precios_conserva_los_que_habia(self):
        self.importar()
        with self.assertRaises(ValueError):
            precios.importar([impresion("Ana")])
        self.assertEqual(Precio.objects.count(), 4)

    def test_la_orden(self):
        hoy = timezone.localtime().isoformat()
        with mock.patch("comandantes.scryfall.indice", return_value={"default_cards": (hoy, "url")}), \
                mock.patch("comandantes.scryfall.cartas", return_value=iter([impresion("Ana", "2.00")])):
            call_command("actualizar_precios", verbosity=0)
        self.assertEqual(precios.fecha(), timezone.localdate())

    def test_si_falla_la_descarga_avisa(self):
        with mock.patch("comandantes.scryfall.indice", side_effect=OSError("caído")), self.assertRaises(CommandError):
            call_command("actualizar_precios", verbosity=0)


class Web(Base):
    def test_filtra_por_tramos_y_suma_las_parejas(self):
        self.importar()
        self.assertContains(self.client.get("/"), "Precio del comandante")
        self.assertEqual(self.nombres("1"), {"Ana", "Eva", "Fito"})
        self.assertEqual(self.nombres("5"), {"Eva+Fito"})
        self.assertEqual(self.nombres("mas"), {"Berto"})
        self.assertEqual(self.nombres(["1", "mas"]), {"Ana", "Eva", "Fito", "Berto"})

    def test_dice_el_precio_en_los_motivos(self):
        self.importar()
        self.assertContains(self.client.get("/", TODO | {"presupuesto": "5"}), "≈ 1,30 €")

    def test_en_la_ficha_y_en_su_pagina(self):
        self.importar()
        for ruta in ("/?nombre=ana", "/comandante/ana"):
            pagina = self.client.get(ruta)
            self.assertContains(pagina, "≈ 0,50 €")
            self.assertContains(pagina, "/Magic/Products/Search?searchString=Ana\"")
            self.assertNotContains(pagina, str(timezone.localdate().year) + "</small>")
            self.assertContains(self.client.get("/en" + ruta), "≈ €0.50")
        self.assertContains(self.client.get("/comandante/berto"), "≈ 1.234,50 €")
        self.assertNotContains(self.client.get("/comandante/cosme"), "≈")

    def test_sin_datos_o_con_datos_viejos_no_sale_nada(self):
        for preparar in (lambda: None, lambda: self.importar(dias=4)):
            preparar()
            self.assertNotContains(self.client.get("/"), "Precio del comandante")
            self.assertNotContains(self.client.get("/comandante/ana"), "≈")
            self.assertEqual(self.nombres("mas"), {"Ana", "Berto", "Cosme", "Eva", "Fito", "Eva+Fito"})

    def test_la_api_no_da_precios(self):
        self.importar()
        self.assertNotIn("presupuesto", [f["clave"] for f in self.client.get("/api/filtros").json()["filtros"]])
        respuesta = self.client.get("/api/comandantes", TODO | {"presupuesto": "mas"})
        self.assertEqual(respuesta.json()["total"], 6)
        self.assertNotContains(respuesta, "€")
