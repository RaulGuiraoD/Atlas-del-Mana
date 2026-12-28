from django.contrib.staticfiles import finders
from django.test import TestCase


class Logo(TestCase):
    def test_cabecera_e_icono_en_las_dos_paginas(self):
        for ruta in ("/", "/glosario"):
            pagina = self.client.get(ruta, follow=True).content.decode()
            for archivo in ("logo.webp", "icono.png", "icono-grande.png"):
                self.assertIn(f"comandantes/logo/{archivo}", pagina, ruta)
                self.assertIsNotNone(finders.find(f"comandantes/logo/{archivo}"), archivo)
