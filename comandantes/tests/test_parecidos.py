from django.test import TestCase

from comandantes import importacion
from comandantes.memoria import cache
from comandantes.models import Carta, Rasgo
from comandantes.parecidos import parecidos

from .cartas import carta


def ident(n):
    return f"00000000-0000-0000-0000-{n:012d}"


class Base(TestCase):
    """Relleno sin rasgos en común, para que haya rasgos raros y comunes."""

    def setUp(self):
        cache.clear()
        self.cuantas = 0
        for n in range(20):
            self.crear(f"Relleno {n}", ("habilidad", "comun"))

    def crear(self, nombre, *rasgos, **extra):
        self.cuantas += 1
        datos = {"oracle_id": ident(self.cuantas), "type_line": "Legendary Creature"} | extra
        importacion.importar_cartas([carta(nombre, **datos)])
        nueva = Carta.objects.get(nombre_en=nombre)
        nueva.rasgos.set([
            Rasgo.objects.get_or_create(grupo=g, clave=c, defaults={"nombre_en": c, "nombre_es": c.title()})[0]
            for g, c in rasgos
        ])
        return nueva

    def nombres(self, *cartas):
        cache.clear()
        return [c.nombre_en for c, _ in parecidos(cartas, "es", 12)]


class Reglas(Base):
    def test_el_estilo_pesa_mas_que_la_habilidad(self):
        origen = self.crear("Origen", ("estilo", "voltron"), ("habilidad", "arrolla"))
        self.crear("Habilidad", ("habilidad", "arrolla"))
        self.crear("Estilo", ("estilo", "voltron"))
        self.assertEqual(self.nombres(origen), ["Estilo", "Habilidad"])

    def test_lo_raro_pesa_mas_que_lo_comun(self):
        origen = self.crear("Origen", ("habilidad", "comun"), ("habilidad", "rara"))
        self.crear("Rara", ("habilidad", "rara"))
        self.assertEqual(self.nombres(origen)[0], "Rara")

    def test_la_raza_pesa_mas_en_los_tribales(self):
        self.crear("Elfo", ("raza", "elf"))
        self.crear("Volador", ("habilidad", "volar"))
        normal = self.crear("Normal", ("raza", "elf"), ("habilidad", "volar"))
        self.assertLess(*(self.nombres(normal).index(n) for n in ("Volador", "Elfo")))
        tribal = self.crear("Tribal", ("raza", "elf"), ("habilidad", "volar"), ("estilo", "tribal"))
        self.assertLess(*(self.nombres(tribal).index(n) for n in ("Elfo", "Volador")))

    def test_fuera_de_los_colores_baja_pero_sale(self):
        origen = self.crear("Origen", ("estilo", "voltron"))
        self.crear("Ajeno", ("estilo", "voltron"), color_identity=["U"])
        self.crear("Propio", ("estilo", "voltron"))
        self.assertEqual(self.nombres(origen), ["Propio", "Ajeno"])

    def test_la_pareja_suma_rasgos_y_colores(self):
        una = self.crear("Una", ("estilo", "voltron"))
        otra = self.crear("Otra", ("estilo", "tokens"), color_identity=["U"])
        self.crear("Mitad", ("estilo", "voltron"))
        self.crear("Todo", ("estilo", "voltron"), ("estilo", "tokens"), color_identity=["G", "U"])
        self.assertEqual(self.nombres(una, otra), ["Todo", "Mitad"])

    def test_sin_prohibidas_ni_trasfondos_ni_la_propia(self):
        origen = self.crear("Origen", ("estilo", "voltron"))
        self.crear("Vetada", ("estilo", "voltron"), legalities={"commander": "banned"})
        self.crear("Fondo", ("estilo", "voltron"), type_line="Legendary Enchantment — Background")
        self.assertEqual(self.nombres(origen), [])

    def test_dice_en_que_coincide_sin_repetir_y_como_mucho_tres(self):
        rasgos = [("estilo", "contadores"), ("mecanica", "contadores"), ("estilo", "voltron"),
                  ("mecanica", "energia"), ("habilidad", "volar")]
        origen = self.crear("Origen", *rasgos)
        self.crear("Gemela", *rasgos)
        cache.clear()
        _, coincide = parecidos([origen], "es", 12)[0]
        self.assertEqual(coincide, ["Contadores +1/+1", "Voltron", "Energia"])


class PaginaYApi(Base):
    def setUp(self):
        super().setUp()
        self.origen = self.crear("Origen", ("estilo", "voltron"))
        self.crear("Hermana", ("estilo", "voltron"))
        cache.clear()

    def test_la_pagina_ensena_origen_parecidos_y_motivos(self):
        pagina = self.client.get("/parecidos", {"carta": self.origen.oracle_id})
        self.assertContains(pagina, "Parecidos a Origen")
        self.assertContains(pagina, "Hermana")
        self.assertContains(pagina, "Coincide en:</b> Voltron")

    def test_la_api_devuelve_cartas_y_coincidencias(self):
        datos = self.client.get("/api/parecidos", {"carta": self.origen.oracle_id}).json()
        self.assertEqual(datos["parecidos"][0]["carta"]["nombre"], "Hermana")
        self.assertEqual(datos["parecidos"][0]["coincide"], ["Voltron"])

    def test_identificadores_malos(self):
        a = self.origen.oracle_id
        for valor in ("", "x", "<script>", f"{a},{a}", f"{a},{ident(1)},{ident(2)}"):
            for url in ("/parecidos", "/api/parecidos"):
                self.assertEqual(self.client.get(url, {"carta": valor}).status_code, 400, (url, valor))

    def test_carta_o_pareja_que_no_existe(self):
        for valor in (ident(999), f"{self.origen.oracle_id},{ident(1)}"):
            for url in ("/parecidos", "/api/parecidos"):
                self.assertEqual(self.client.get(url, {"carta": valor}).status_code, 404, (url, valor))

    def test_una_pareja_de_verdad_en_cualquier_orden(self):
        for n, nombre in ((501, "Ana"), (502, "Bea")):
            self.crear(nombre, ("estilo", "voltron"), oracle_id=ident(n), oracle_text="Partner (Texto.)")
        importacion.calcular_parejas()
        for valor in (f"{ident(501)},{ident(502)}", f"{ident(502)},{ident(501)}"):
            self.assertContains(self.client.get("/parecidos", {"carta": valor}), "Parecidos a Ana y Bea")

    def test_limite_de_peticiones(self):
        self.addCleanup(cache.clear)
        for _ in range(60):
            self.client.get("/parecidos", {"carta": "x"})
        self.assertEqual(self.client.get("/parecidos", {"carta": "x"}).status_code, 429)

    def test_cada_resultado_enlaza_a_sus_parecidos(self):
        self.assertContains(self.client.get("/", {"nombre": "origen"}), f'href="/parecidos?carta={self.origen.oracle_id}"')
