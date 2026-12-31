"""Con todo en «Me da igual»: unos pocos de colores variados, no la lista entera."""

from datetime import date
from unittest import mock

from django.test import SimpleTestCase, TestCase

from comandantes import importacion
from comandantes.memoria import cache
from comandantes.variados import MUESTRA, variar

from .cartas import carta

TODO = {"colores": "any", "mv": "any", "cantidad": "any", "estilo": "any"}


class Eleccion(SimpleTestCase):
    def test_primero_colores_distintos(self):
        identidades = {(n,): "G" for n in range(100)} | {(100 + n,): f"color {n}" for n in range(MUESTRA - 1)}
        elegidas = variar(identidades, "x")
        self.assertEqual(len(elegidas), MUESTRA)
        self.assertEqual(len({identidades[c] for c in elegidas}), MUESTRA)

    def test_se_completa_aunque_falten_colores(self):
        elegidas = variar({(n,): "G" for n in range(50)}, "x")
        self.assertEqual(len(set(elegidas)), MUESTRA)

    def test_ninguna_carta_sale_dos_veces(self):
        parejas = {(1, n): f"color {n}" for n in range(2, 40)} | {(n,): "G" for n in range(50, 80)}
        cartas = [pk for ids in variar(parejas, "x") for pk in ids]
        self.assertEqual(len(cartas), len(set(cartas)))

    def test_la_misma_semilla_da_lo_mismo(self):
        identidades = {(n,): str(n % 7) for n in range(200)}
        self.assertEqual(variar(identidades, "a"), variar(identidades, "a"))
        self.assertNotEqual(variar(identidades, "a"), variar(identidades, "b"))


class Pagina(TestCase):
    def setUp(self):
        cache.clear()

    def importar(self, cuantas=60):
        importacion.importar_cartas([carta(f"Mago {n:02}") for n in range(cuantas)])

    def abrir(self, ruta="/", **datos):
        return self.client.get(ruta, TODO | datos)

    def nombres(self, respuesta):
        return [c["nombre"] for grupo in respuesta.context["resultados"] for c in grupo["cartas"]]

    def test_todo_igual_saca_unos_pocos(self):
        self.importar()
        respuesta = self.abrir()
        self.assertEqual(len(self.nombres(respuesta)), MUESTRA)
        self.assertContains(respuesta, "Un poco de todo")
        self.assertContains(respuesta, f"Otros {MUESTRA}")
        self.assertContains(respuesta, "Ver todos los comandantes")
        self.assertNotContains(respuesta, 'class="paginas')
        self.assertNotContains(respuesta, "El destino ha elegido")

    def test_al_volver_atras_siguen_los_mismos(self):
        self.importar()
        self.assertEqual(self.nombres(self.abrir()), self.nombres(self.abrir()))
        self.assertNotEqual(self.nombres(self.abrir()), self.nombres(self.abrir(pagina=2)))

    def test_cambian_cada_dia(self):
        self.importar()
        dias = []
        for dia in (1, 2):
            with mock.patch("comandantes.paginas.timezone.localdate", return_value=date(2026, 1, dia)):
                dias.append(self.nombres(self.abrir()))
        self.assertNotEqual(*dias)

    def test_otros_y_compartir(self):
        self.importar()
        respuesta = self.abrir(pagina=3)
        self.assertIn("pagina=4", respuesta.context["otros"])
        self.assertIn("pagina=3", respuesta.context["compartir"])
        self.assertIn("pagina=1", self.abrir(pagina=1000).context["otros"].split("&")[-1])

    def test_con_algo_elegido_sale_la_lista(self):
        self.importar()
        for datos in ({"cantidad": "1"}, {"colores": "G"}, {"tipo": "criatura"}):
            respuesta = self.abrir(**datos)
            self.assertNotContains(respuesta, "Un poco de todo")
            self.assertContains(respuesta, "Página 1 de 3")

    def test_si_hay_pocos_salen_todos(self):
        self.importar(MUESTRA)
        respuesta = self.abrir()
        self.assertEqual(len(self.nombres(respuesta)), MUESTRA)
        self.assertNotContains(respuesta, "Un poco de todo")

    def test_la_sorpresa_sigue_siendo_una(self):
        self.importar()
        respuesta = self.abrir(sorpresa=1)
        self.assertEqual(len(self.nombres(respuesta)), 1)
        self.assertNotContains(respuesta, "Un poco de todo")

    def test_la_api_no_cambia(self):
        self.importar()
        datos = self.abrir("/api/comandantes").json()
        self.assertEqual((datos["total"], len(datos["resultados"])), (60, 24))

    def test_en_ingles(self):
        self.importar()
        self.assertContains(self.abrir("/en/"), "A bit of everything")
