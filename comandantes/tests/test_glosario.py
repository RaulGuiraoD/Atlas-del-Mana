from django.test import TestCase

from comandantes import importacion

from .cartas import carta


class Glosario(TestCase):
    def setUp(self):
        importacion.importar_cartas([
            carta("Ave", keywords=["Flying"], type_line="Legendary Creature — Bird"),
        ])

    def abrir(self, **datos):
        return self.client.get("/glosario", datos)

    def terminos(self, respuesta):
        return {(s["clave"], t["nombre"]) for s in respuesta.context["secciones"] for t in s["terminos"]}

    def test_muestra_lo_que_hay_con_su_descripcion(self):
        respuesta = self.abrir()
        terminos = self.terminos(respuesta)
        self.assertIn(("habilidad", "Vuela"), terminos)
        self.assertIn(("raza", "Bird"), terminos)
        self.assertIn(("estilo", "Voltron"), terminos)
        self.assertNotIn(("habilidad", "Prisa"), terminos)
        self.assertContains(respuesta, "Solo pueden bloquearla criaturas con volar o alcance.")

    def test_buscar_sin_tildes_ni_mayusculas(self):
        terminos = self.terminos(self.abrir(q="VEHICULOS"))
        self.assertIn(("estilo", "Vehículos"), terminos)
        self.assertNotIn(("estilo", "Voltron"), terminos)

    def test_buscar_por_el_nombre_en_ingles(self):
        self.assertEqual(self.terminos(self.abrir(q="flying")), {("habilidad", "Vuela")})

    def test_sin_coincidencias(self):
        self.assertContains(self.abrir(q="<script>x"), "No hay nada que coincida")
        self.assertNotContains(self.abrir(q="<script>x"), "<script>x")

    def test_abre_una_seccion(self):
        secciones = self.abrir(tipo="estilo").context["secciones"]
        self.assertEqual([s["clave"] for s in secciones if s["abierta"]], ["estilo"])

    def test_termino_nuevo_sin_descripcion(self):
        importacion.importar_cartas([carta("Raro", type_line="Legendary Creature — Zzz")])
        self.assertContains(self.abrir(q="zzz"), "Todavía sin descripción")

    def test_enlace_desde_los_filtros(self):
        self.assertContains(self.client.get("/"), 'href="/glosario')
