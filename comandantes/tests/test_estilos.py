from django.test import TestCase

from comandantes import estilos, importacion
from comandantes.models import Carta

from .cartas import carta


def etiqueta(slug, cartas=(), ident=None, hijas=()):
    return {"id": ident or slug, "slug": slug, "child_ids": list(hijas),
            "taggings": [{"oracle_id": f"id-{c}"} for c in cartas]}


class Asignar(TestCase):
    def estilos(self, nombre):
        return set(Carta.objects.get(nombre_en=nombre).rasgos.filter(grupo="estilo").values_list("clave", flat=True))

    def importar(self, cartas, etiquetas=(), correcciones=None):
        importacion.importar_cartas(cartas)
        importacion.importar_estilos(list(etiquetas), correcciones or {})

    def test_por_el_texto(self):
        self.importar([carta("Mago", oracle_text="Whenever you cast an instant or sorcery spell, draw.")])
        self.assertIn("spellslinger", self.estilos("Mago"))

    def test_el_texto_recordatorio_no_cuenta(self):
        self.importar([carta("Calma", oracle_text="Ward (Instant or sorcery spells too.)")])
        self.assertEqual(self.estilos("Calma"), set())

    def test_pillowfort_por_el_texto(self):
        for texto in ("Whenever an opponent attacks you with two or more creatures, draw a card.",
                      "No more than one creature can attack you each combat.",
                      "Each player may attack only the nearest opponent.",
                      "Prevent all combat damage that would be dealt this turn."):
            self.assertIn("pillowfort", estilos.por_texto(texto), texto)
        for texto in ("Whenever you attack, draw a card.", "Attacking tokens you control have double strike.",
                      "Whenever a creature attacks one of your opponents, draw a card."):
            self.assertNotIn("pillowfort", estilos.por_texto(texto), texto)

    def test_el_veneno_es_alt_win(self):
        for texto in ("Flying\nInfect (This creature deals damage as counters.)",
                      "Whenever this deals combat damage to a player, that player gets two poison counters.",
                      "Each opponent who has three or more poison counters loses 1 life."):
            self.assertIn("alt-win", estilos.por_texto(texto), texto)
        for texto in ("You can't get poison counters.", "Creatures your opponents control lose infect."):
            self.assertNotIn("alt-win", estilos.por_texto(texto), texto)

    def test_reglas_por_estilo(self):
        for clave, texto in (
            ("aggro", "Creatures you control get +1/+0."),
            ("aggro", "Whenever a creature you control deals combat damage to a player, draw a card."),
            ("contadores", "Whenever Ana attacks, proliferate twice."),
            ("reanimator", "{T}: Return target creature card from your graveyard to your hand."),
            ("spellslinger", "Whenever you cast your second spell each turn, draw a card."),
            ("tierras", "When you discard a land card, draw a card."),
            ("big-mana", "If you would lose unspent mana, that mana becomes colorless instead."),
            ("robo", "{T}: Draw three cards."),
            ("control", "Flying\n{T}: Destroy target creature. It can't be regenerated."),
            ("control", "Creatures your opponents control get -2/-2."),
            ("stax", "Creatures your opponents control enter tapped."),
            ("blink", "Exile another target creature you control, then return it to the battlefield."),
            ("aristocrats", "Whenever a creature an opponent controls dies, scry 1.\nWhenever another creature you control dies, draw a card."),
            ("superfriends", "Planeswalkers you control have hexproof."),
        ):
            self.assertIn(clave, estilos.por_texto(texto), texto)

    def test_reglas_que_no_deben_saltar(self):
        for clave, texto in (
            ("control", "{2}{U}: Untap target creature."),
            ("control", "{2}{R}, Discard this card: Destroy target artifact."),
            ("control", "{T}: Return target creature card from your graveyard to your hand."),
            ("control", "{3}, {T}: Return target creature you control to its owner's hand."),
            ("control", "{1}, Sacrifice another creature: Ana deals 2 damage to target player."),
            ("big-mana", "Noncreature spells you cast cost {1} less to cast."),
            ("reanimator", "Exile a creature card from your graveyard: Draw a card."),
            ("robo", "When Ana enters, draw a card."),
            ("robo", "Discard your hand. They draw seven cards."),
            ("spellslinger", "Whenever an opponent casts their second spell each turn, scry 1."),
            ("spellslinger", "Whenever you cast a spell that targets Ana, draw a card."),
            ("blink", "{3}{R}: Exile Ana, then return her to the battlefield transformed under her owner's control."),
            ("aristocrats", "Whenever a creature an opponent controls dies, draw a card."),
            ("voltron", "Target non-Equipment artifact or non-Aura enchantment you control becomes a creature."),
            ("superfriends", "Creatures can't attack you or planeswalkers you control."),
        ):
            self.assertNotIn(clave, estilos.por_texto(texto), texto)

    def test_voltron_si_golpea_el_comandante(self):
        golpe = "Whenever Ana deals combat damage to a player, draw a card."
        self.assertIn("voltron", estilos.por_texto("Flying\n" + golpe, "Ana, la Brava"))
        self.assertNotIn("voltron", estilos.por_texto(golpe, "Ana, la Brava"))
        self.assertNotIn("voltron", estilos.por_texto("Flying\n" + golpe, "Bea"))

    def test_voltron_para_los_grandes_sin_otro_estilo(self):
        self.importar([carta("Coloso", oracle_text="Flying", power="6"), carta("Pequeño", oracle_text="Flying", power="2"),
                       carta("Mazo", oracle_text="Flying\nWhenever you draw a card, scry 1.", power="6")])
        for texto in ("Other creatures you control have flying.", "Indestructible\nAs long as your devotion to red is less than five, this isn't a creature."):
            self.assertEqual(estilos.por_defecto(texto, "6"), set(), texto)
        self.assertEqual(self.estilos("Coloso"), {"voltron"})
        self.assertEqual(self.estilos("Pequeño"), set())
        self.assertEqual(self.estilos("Mazo"), {"robo"})

    def test_por_etiqueta_de_la_comunidad_y_sus_hijas(self):
        self.importar(
            [carta("Amigo"), carta("Jefe")],
            [etiqueta("group-hug", ["Amigo"]), etiqueta("typal-creature", hijas=["x"]),
             etiqueta("typal-elf", ["Jefe"], ident="x")],
        )
        self.assertEqual(self.estilos("Amigo"), {"group-hug"})
        self.assertEqual(self.estilos("Jefe"), {"tribal"})

    def test_la_etiqueta_no_basta_si_el_texto_no_acompana(self):
        for clave, slug, no, si in (
            ("stax", "tax", "Whenever an opponent casts a spell, draw a card.", "Creatures can't attack unless you're paid {1}."),
            ("mill", "synergy-mill", "Exile the top card of your library. You may play it.", "Whenever a card is put into your graveyard, scry 1."),
            ("blink", "flicker", "Exile Ana, then return her to the battlefield transformed.", "Exile Ana. Return her to the battlefield tapped."),
        ):
            with self.subTest(clave):
                self.importar([carta("No", oracle_text=no), carta("Si", oracle_text=si)], [etiqueta(slug, ["No", "Si"])])
                self.assertNotIn(clave, self.estilos("No"))
                self.assertIn(clave, self.estilos("Si"))

    def test_las_etiquetas_llegan_en_flujo(self):
        importacion.importar_cartas([carta("Amigo")])
        importacion.importar_estilos(iter([etiqueta("group-hug", ["Amigo"])]), {})
        self.assertEqual(self.estilos("Amigo"), {"group-hug"})

    def test_las_correcciones_mandan_y_sobreviven(self):
        correcciones = {"Amigo": {"añadir": ["voltron"], "quitar": ["group-hug"]}}
        for _ in range(2):
            self.importar([carta("Amigo")], [etiqueta("group-hug", ["Amigo"])], correcciones)
        self.assertEqual(self.estilos("Amigo"), {"voltron"})

    def test_correccion_con_estilo_inventado(self):
        with self.assertRaises(ValueError):
            self.importar([carta("Amigo")], correcciones={"Amigo": {"añadir": ["nada"]}})

    def test_cada_estilo_tiene_descripcion(self):
        self.assertEqual(len(estilos.ESTILOS), 31)
        self.assertTrue(all(e.descripcion_es and e.descripcion_en for e in estilos.ESTILOS.values()))


class Filtrar(TestCase):
    def setUp(self):
        importacion.importar_cartas([carta("Amigo"), carta("Otro")])
        importacion.importar_estilos([etiqueta("group-hug", ["Amigo"])], {})

    def buscar(self, **extra):
        return self.client.get("/api/comandantes", {"colores": "any", "mv": "any", "cantidad": "any", **extra})

    def test_es_obligatorio(self):
        self.assertEqual(self.buscar().status_code, 400)
        self.assertEqual(self.buscar(estilo="any").json()["total"], 2)

    def test_filtra(self):
        self.assertEqual(self.buscar(estilo="group-hug,voltron").json()["total"], 1)
        self.assertEqual(self.buscar(estilo="nada").status_code, 400)

    def test_opciones_con_descripcion(self):
        filtros = self.client.get("/api/filtros").json()["filtros"]
        estilo = next(f for f in filtros if f["clave"] == "estilo")
        self.assertTrue(estilo["obligatorio"])
        self.assertEqual(len(estilo["opciones"]), 32)
        hug = next(o for o in estilo["opciones"] if o["valor"] == "group-hug")
        self.assertEqual((hug["nombre"], hug["descripcion"]), ("Group hug", "Dar cartas o maná a toda la mesa."))


class Correcciones(TestCase):
    def test_nombre_mal_escrito(self):
        with self.assertRaises(ValueError):
            importacion.importar_estilos([], {"No existe": {"añadir": ["combo"]}})

    def test_un_comandante_puede_tener_varios_estilos(self):
        nombre = "Atraxa, Praetors' Voice"
        importacion.importar_cartas([carta(nombre, oracle_text="Flying\nAt the beginning of your end step, proliferate.")])
        importacion.importar_estilos([], {nombre: estilos.correcciones()[nombre]})
        claves = set(Carta.objects.get().rasgos.filter(grupo="estilo").values_list("clave", flat=True))
        self.assertEqual(claves, {"contadores", "superfriends", "alt-win"})

    def test_no_se_contradicen(self):
        for nombre, cambios in estilos.correcciones().items():
            self.assertFalse(set(cambios.get("añadir", [])) & set(cambios.get("quitar", [])), nombre)
