import json

from django.test import TestCase

from comandantes import estilos, importacion
from comandantes.memoria import cache

from .cartas import carta

TODO = {"colores": "any", "mv": "any", "cantidad": "any", "estilo": "any"}


class Vista(TestCase):
    def setUp(self):
        cache.clear()
        importacion.importar_cartas([carta("Elfo")])

    def abrir(self, **datos):
        return self.client.get("/", datos)

    def test_el_formulario_lleva_el_pentagono(self):
        respuesta = self.abrir()
        self.assertContains(respuesta, 'class="pentagono"')
        self.assertContains(respuesta, 'id="nombres-colores"')
        self.assertContains(respuesta, "comandantes/buscador.js")

    def test_con_resultados_desaparece_el_formulario(self):
        respuesta = self.abrir(**TODO)
        self.assertNotContains(respuesta, 'class="pentagono"')
        self.assertContains(respuesta, "Cambiar filtros")

    def test_cambiar_filtros_conserva_lo_marcado(self):
        respuesta = self.abrir(**TODO, editar="1")
        self.assertContains(respuesta, 'class="pentagono"')
        self.assertContains(respuesta, 'value="any" checked')
        self.assertIsNone(respuesta.context["resultados"])


class Correcciones(TestCase):
    def test_solo_usan_estilos_que_existen(self):
        datos = json.loads(estilos.CORRECCIONES.read_text(encoding="utf-8"))
        for cambios in datos.values():
            self.assertFalse((set(cambios.get("añadir", [])) | set(cambios.get("quitar", []))) - set(estilos.ESTILOS))

    def test_anti_venom_es_voltron(self):
        self.assertIn("voltron", estilos.correcciones()["Anti-Venom, Horrifying Healer"]["añadir"])
