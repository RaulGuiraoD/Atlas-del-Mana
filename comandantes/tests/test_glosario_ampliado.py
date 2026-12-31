from collections import defaultdict
from unittest.mock import patch

from django.test import TestCase

from comandantes import importacion
from comandantes.estilos import ESTILOS
from comandantes.glosario import descripciones, detalles, ejemplos_a_mano
from comandantes.memoria import cache
from comandantes.models import Carta, Rasgo

from .cartas import carta


class Textos(TestCase):
    def test_todo_tiene_detalle_y_nada_sobra(self):
        textos, largos = descripciones(), detalles()
        self.assertEqual(set(largos["estilo"]), set(ESTILOS))
        for grupo in ("habilidad", "mecanica", "pareja"):
            self.assertEqual(set(largos[grupo]), set(textos[grupo]), grupo)
        self.assertLessEqual(set(largos["raza"]), set(textos["raza"]))

    def test_sin_notas_internas(self):
        for textos in (descripciones(), detalles()):
            self.assertNotIn("seek", textos["mecanica"])
            self.assertNotIn("Scryfall", str(textos))

    def test_el_chacal_no_se_llama_perro(self):
        Rasgo.objects.create(grupo="raza", clave="jackal", nombre_en="Jackal")
        importacion._nombrar_razas({(("jackal",), ("perro",)): 3, (("dog",), ("perro",)): 1})
        self.assertEqual(Rasgo.objects.get(clave="jackal").nombre_es, "Chacal")

    def test_los_detalles_son_breves(self):
        for grupo, terminos in detalles().items():
            for clave, texto in terminos.items():
                self.assertTrue(40 <= len(texto) <= 300, (grupo, clave, len(texto)))


class EjemplosAMano(TestCase):
    # Términos con las mismas pocas cartas: no hay otra portada que poner.
    SIN_ALTERNATIVA = [
        {"habilidad/daybound", "habilidad/nightbound"},
        {"habilidad/mountaincycling", "habilidad/typecycling"},
        {"habilidad/reconfigure", "raza/equipment"},
        {"habilidad/vanishing", "mecanica/imprint", "raza/incarnation"},
        {"mecanica/pack tactics", "raza/gnoll"},
    ]

    def test_ninguna_portada_se_repite(self):
        portadas = defaultdict(set)
        for grupo, terminos in ejemplos_a_mano().items():
            for clave, nombres in terminos.items():
                portadas[nombres[0]].add(f"{grupo}/{clave}")
        for nombre, terminos in portadas.items():
            if len(terminos) > 1:
                self.assertIn(terminos, self.SIN_ALTERNATIVA, nombre)

    def test_son_terminos_del_glosario_y_no_mas_de_tres(self):
        textos = {**descripciones(), "estilo": ESTILOS}
        for grupo, terminos in ejemplos_a_mano().items():
            self.assertLessEqual(set(terminos), set(textos[grupo]), grupo)
            for clave, nombres in terminos.items():
                self.assertTrue(1 <= len(set(nombres)) == len(nombres) <= 3, (grupo, clave))


class Terminos(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        colores = (["G"], ["G"], ["U"], ["G", "U"], ["B"])
        importacion.importar_cartas([
            carta(f"Ave {n}", keywords=["Flying"], type_line="Legendary Creature — Bird", color_identity=c)
            for n, c in enumerate(colores)
        ])
        self.voltron = Rasgo.objects.create(grupo="estilo", clave="voltron", nombre_en="Voltron", nombre_es="Voltron")
        for c in Carta.objects.exclude(nombre_en="Ave 4"):
            c.rasgos.add(self.voltron)

    def termino(self, clave="habilidad", nombre="Vuela"):
        secciones = self.client.get("/glosario").context["secciones"]
        return next(t for s in secciones if s["clave"] == clave for t in s["terminos"] if t["nombre"] == nombre)

    def test_hasta_tres_ejemplos_distintos_y_de_varios_colores(self):
        ejemplos = [e["nombre"] for e in self.termino()["ejemplos"]]
        self.assertEqual(len(ejemplos), 3)
        self.assertEqual(len(set(ejemplos)), 3)
        self.assertNotEqual({"Ave 0", "Ave 1"} & set(ejemplos), {"Ave 0", "Ave 1"})

    def test_solo_se_ve_uno_sin_javascript(self):
        pagina = self.client.get("/glosario", {"q": "flying"}).content.decode()
        self.assertEqual(pagina.count('<a class="ejemplo"'), 3)
        self.assertEqual(pagina.count('" hidden>\n              <img'), 2)

    def test_la_carta_lleva_a_su_pagina(self):
        for raiz in ("", "/en"):
            pagina = self.client.get(f"{raiz}/glosario", {"q": "flying"}).content.decode()
            self.assertIn(f'<a class="ejemplo" href="{raiz}/comandante/ave-0">', pagina)

    def test_mandan_los_ejemplos_a_mano_si_encajan(self):
        a_mano = {"habilidad": {"flying": ["Ave 4", "No existe", "Ave 2"]}}
        with patch("comandantes.glosario.ejemplos_a_mano", return_value=a_mano):
            ejemplos = [e["nombre"] for e in self.termino()["ejemplos"]]
        self.assertEqual(ejemplos[:2], ["Ave 4", "Ave 2"])
        self.assertEqual(len(ejemplos), 3)

    def test_datos_del_termino(self):
        datos = self.termino()["datos"]
        self.assertEqual(datos["total"], 5)
        self.assertEqual([c["letra"] for c in datos["colores"]], ["G", "U"])
        self.assertEqual(datos["estilos"], ["Voltron"])

    def test_el_enlace_lleva_a_esos_comandantes(self):
        for clave, nombre in (("habilidad", "Vuela"), ("raza", "Bird"), ("estilo", "Voltron")):
            datos = self.termino(clave, nombre)["datos"]
            self.assertEqual(self.client.get("/?" + datos["busqueda"]).context["total"], datos["total"], nombre)

    def test_un_cambiaformas_cuenta_en_todas_las_razas(self):
        importacion.importar_cartas([carta("Todo", keywords=["Changeling"], oracle_text="Changeling")])
        datos = self.termino("raza", "Bird")["datos"]
        self.assertEqual(self.client.get("/?" + datos["busqueda"]).context["total"], datos["total"])

    def test_parejas(self):
        importacion.importar_cartas([carta(n, oracle_text="Partner (Texto.)") for n in ("Ana", "Bea")])
        importacion.calcular_parejas()
        datos = self.termino("pareja", "Partner")["datos"]
        self.assertEqual(datos["total"], 1)
        self.assertEqual(self.client.get("/?" + datos["busqueda"]).context["total"], 1)

    def test_sin_comandantes_no_hay_enlace(self):
        self.assertIsNone(self.termino("estilo", "Combo")["datos"])
