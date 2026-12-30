import re
from pathlib import Path

from django.test import SimpleTestCase

RAIZ = Path(__file__).resolve().parent.parent
ESTATICOS = RAIZ / "static" / "comandantes"


def leer(nombre):
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


class Reposo(SimpleTestCase):
    """Lo que se mueve sin parar va a un solo ritmo, no al de la pantalla (hasta 165 veces por segundo)."""

    def test_toda_pagina_con_fondo_lleva_el_latido_antes(self):
        con_fondo = 0
        for plantilla in (RAIZ / "templates" / "comandantes").glob("*.html"):
            texto = plantilla.read_text(encoding="utf-8")
            if "comandantes/fondo.js" in texto or "comandantes/fondo.html" in texto:
                con_fondo += 1
                self.assertIn("comandantes/latido.js", texto, plantilla.name)
                self.assertLess(texto.index("comandantes/latido.js"), texto.index("comandantes/fondo.js"), plantilla.name)
        self.assertGreater(con_fondo, 5)

    def test_el_fondo_no_tiene_bucle_propio(self):
        codigo = leer("fondo.js")
        self.assertNotIn("requestAnimationFrame", codigo)
        self.assertIn("Latido.encender", codigo)
        self.assertIn("Latido.apagar", codigo)

    def test_el_latido_no_pasa_de_30_y_las_escenas_lo_siguen(self):
        self.assertLessEqual(int(re.search(r"RITMO = (\d+)", leer("latido.js"))[1]), 30)
        self.assertEqual(len(re.findall(r"cada: [1-9]", leer("fondo.js"))), 6)

    def test_las_horas_se_leen_antes_de_escribirlas(self):
        # Alternarlo hacía recalcular los estilos una vez por animación.
        codigo = leer("latido.js")
        self.assertLess(codigo.index("playState"), codigo.index("animacion.currentTime = hora"))
        self.assertNotIn("currentTime +=", codigo)

    def test_el_latido_lleva_el_fondo_y_el_pentagono(self):
        codigo = leer("latido.js")
        self.assertIn('".magia, .pentagono"', codigo)
        self.assertIn('"quieto" in raiz.dataset', codigo)

    def test_lo_plegado_no_deja_transiciones_colgadas(self):
        # Al cambiar de grimorio, unas 4700 opciones de desplegables cerrados se quedaban a medias.
        self.assertIn("details:not([open]) .opciones label > span { transition: none; }", leer("css/buscador.css"))
