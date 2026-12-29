from django.test import SimpleTestCase

from comandantes import rasgos
from comandantes.importacion import _inicio

from .cartas import carta


class DeLaCarta(SimpleTestCase):
    def claves(self, grupo, **extra):
        return {c for g, c in rasgos.de_carta(carta("X", **extra)) if g == grupo}

    def test_razas_y_clases_de_criaturas(self):
        self.assertEqual(self.claves("raza", type_line="Legendary Creature — Elf Warrior"), {"elf", "warrior"})
        self.assertEqual(self.claves("raza", type_line="Legendary Creature — Time Lord Doctor"), {"time-lord", "doctor"})
        self.assertEqual(self.claves("raza", type_line="Legendary Enchantment — Background"), set())

    def test_cambiaformas_vale_para_cualquier_raza(self):
        self.assertIn("*", self.claves("raza", keywords=["Changeling"]))

    def test_habilidades(self):
        self.assertEqual(self.claves("habilidad", keywords=["Flying", "Haste", "Mill"]), {"flying", "haste"})

    def test_mecanicas_por_palabra_o_por_texto(self):
        self.assertEqual(self.claves("mecanica", keywords=["Mutate"]), {"mutar"})
        self.assertEqual(self.claves("mecanica", oracle_text="You get {E}{E}."), {"energia"})
        self.assertEqual(self.claves("mecanica", oracle_text="Sacrifice another creature: draw."), {"sacrificio"})

    def test_tipo_de_carta_de_la_cara_frontal(self):
        self.assertEqual(self.claves("tipo", type_line="Legendary Artifact — Vehicle"), {"artefacto", "vehiculo"})

    def test_fuerza_y_resistencia_por_tramos(self):
        self.assertEqual(self.claves("fuerza", power="7", toughness="1"), {"7+"})
        self.assertEqual(self.claves("resistencia", power="7", toughness="1"), {"0-2"})
        self.assertEqual(self.claves("fuerza", power="1+*", toughness="4"), {"variable"})


class DeLasImpresiones(SimpleTestCase):
    def test_junta_rarezas_colecciones_y_anios(self):
        impresiones = [
            {"rarity": "rare", "set": "bbb", "set_name": "B", "released_at": "2024-05-01"},
            {"rarity": "uncommon", "set": "aaa", "set_name": "A", "released_at": "2019-01-01"},
        ]
        datos = rasgos.de_impresiones(impresiones)
        self.assertEqual({c for g, c in datos if g == "rareza"}, {"rare", "uncommon"})
        self.assertEqual({c for g, c in datos if g == "coleccion"}, {"aaa", "bbb"})
        self.assertEqual({c for g, c in datos if g == "anio"}, {"2019", "2024"})

    def test_universes_beyond_segun_la_primera_impresion(self):
        base = {"rarity": "rare", "set": "x", "set_name": "X"}
        original = {**base, "released_at": "2019-01-01"}
        cruce = {**base, "released_at": "2024-01-01", "promo_types": ["universesbeyond"]}
        self.assertIn(("universo", "magic"), rasgos.de_impresiones([cruce, original]))
        self.assertIn(("universo", "ub"), rasgos.de_impresiones([cruce]))


class Catalogos(SimpleTestCase):
    catalogos = {"habilidad": {"Flying", "Annihilator", "Partner", "Mutate"}, "mecanica": {"Explore", "Raid"}}

    def claves(self, grupo, palabras):
        datos = rasgos.de_carta(carta("X", keywords=palabras), self.catalogos)
        return {c for g, c in datos if g == grupo}

    def test_entran_todas_las_de_los_catalogos(self):
        palabras = ["Annihilator", "Explore", "Raid", "Nombre propio"]
        self.assertEqual(self.claves("habilidad", palabras), {"annihilator"})
        self.assertEqual(self.claves("mecanica", palabras), {"explore", "raid"})

    def test_sin_mecanicas_que_solo_existen_en_digital(self):
        """Scryfall apunta «Seek» a las cartas con «Seek out», que es otra mecánica."""
        catalogos = {"mecanica": {"Seek", "Seek out"}}
        datos = rasgos.de_carta(carta("X", keywords=["Seek", "Seek out"]), catalogos)
        self.assertEqual({c for g, c in datos if g == "mecanica"}, {"seek out"})

    def test_sin_repetir_ni_mezclar_las_parejas(self):
        self.assertEqual(self.claves("habilidad", ["Partner", "Mutate"]), set())
        self.assertEqual(self.claves("mecanica", ["Mutate"]), {"mutar"})


class NombreImpreso(SimpleTestCase):
    def test_corta_antes_del_guion_y_descarta_signos_sin_cerrar(self):
        self.assertEqual(_inicio("Potenciar - {3}: Algo."), "Potenciar")
        self.assertEqual(_inicio("¡Enciende el motor! (Texto.)"), "¡Enciende el motor!")
        self.assertEqual(_inicio("¡Enciende el motor, ya!"), "")
