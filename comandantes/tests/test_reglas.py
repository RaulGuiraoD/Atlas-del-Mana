from django.test import SimpleTestCase

from comandantes import reglas

from .cartas import carta


class PuedeSerComandante(SimpleTestCase):
    def test_criatura_legendaria(self):
        self.assertTrue(reglas.es_comandante(carta("a")))

    def test_criatura_normal_no(self):
        self.assertFalse(reglas.es_comandante(carta("a", type_line="Creature — Elf")))

    def test_vehiculo_legendario(self):
        self.assertTrue(reglas.es_comandante(carta("a", type_line="Legendary Artifact — Vehicle")))

    def test_nave_solo_con_fuerza(self):
        tipo = "Legendary Artifact — Spacecraft"
        self.assertFalse(reglas.es_comandante(carta("a", type_line=tipo)))
        self.assertTrue(reglas.es_comandante(carta("a", type_line=tipo, power="4", toughness="4")))

    def test_texto_que_lo_permite(self):
        c = carta("a", type_line="Legendary Planeswalker — Teferi",
                  oracle_text="a can be your commander.")
        self.assertTrue(reglas.es_comandante(c))

    def test_criatura_fuera_del_campo(self):
        c = carta("Grist", type_line="Legendary Planeswalker — Grist",
                  oracle_text="As long as Grist isn't on the battlefield, it's a 1/1 Insect creature in addition to its other types.")
        self.assertTrue(reglas.es_comandante(c))

    def test_solo_cuenta_la_cara_frontal(self):
        c = carta("a", type_line="Legendary Enchantment // Legendary Creature — God",
                  card_faces=[{"type_line": "Legendary Enchantment"},
                              {"type_line": "Legendary Creature — God"}])
        self.assertFalse(reglas.es_comandante(c))

    def test_ilegal_o_solo_digital_no(self):
        self.assertFalse(reglas.es_comandante(carta("a", legalities={"commander": "not_legal"})))
        self.assertFalse(reglas.es_comandante(carta("a", games=["arena"], legalities={"commander": "not_legal"})))

    def test_prohibida_se_guarda(self):
        self.assertTrue(reglas.es_comandante(carta("a", legalities={"commander": "banned"})))


class TipoDePareja(SimpleTestCase):
    def test_variantes(self):
        casos = {
            "Partner (You can have two commanders.)": ("partner", ""),
            "Flying\nPartner": ("partner", ""),
            "Partner with Toothy, Imaginary Friend (When this enters...)": ("partner_con", "Toothy, Imaginary Friend"),
            "Partner—Friends forever (You can have two commanders.)": ("partner_grupo", "Friends forever"),
            "Choose a Background (You can have a Background as a second commander.)": ("trasfondo", ""),
            "Doctor's companion (You can have two commanders.)": ("doctor", ""),
            "Flying": ("", ""),
        }
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertEqual(reglas.tipo_pareja(carta("a", oracle_text=texto)), esperado)

    def test_doctor_sin_otros_tipos(self):
        self.assertTrue(reglas.es_doctor(carta("a", type_line="Legendary Creature — Time Lord Doctor")))
        self.assertFalse(reglas.es_doctor(carta("a", type_line="Legendary Creature — Human Doctor")))


class Cobertura(SimpleTestCase):
    def test_vale_aunque_scryfall_envie_la_impresion_digital(self):
        self.assertTrue(reglas.es_comandante(carta("Reina", games=["mtgo"], digital=True)))

    def test_la_carta_fusionada_no_es_comandante(self):
        partes = [{"component": "meld_part", "name": "Mitad"}, {"component": "meld_result", "name": "Fusion"}]
        self.assertFalse(reglas.es_comandante(carta("Fusion", all_parts=partes)))
        self.assertTrue(reglas.es_comandante(carta("Mitad", all_parts=partes)))
