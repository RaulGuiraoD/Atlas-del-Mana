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

    def test_por_etiqueta_de_la_comunidad_y_sus_hijas(self):
        self.importar(
            [carta("Amigo"), carta("Jefe")],
            [etiqueta("group-hug", ["Amigo"]), etiqueta("typal-creature", hijas=["x"]),
             etiqueta("typal-elf", ["Jefe"], ident="x")],
        )
        self.assertEqual(self.estilos("Amigo"), {"group-hug"})
        self.assertEqual(self.estilos("Jefe"), {"tribal"})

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
