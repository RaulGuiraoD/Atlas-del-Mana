import re
from pathlib import Path

from django.test import TestCase

from comandantes.memoria import cache

ESTATICOS = Path(__file__).parent.parent / "static" / "comandantes"
PAGINAS = ["/", "/glosario", "/partida", "/cuestionario", "/favoritos", "/parecidos", "/sugerencias"]
NUEVOS = ["maldito", "abisal", "feerico", "estelar", "draconico"]


def paleta(nombre):
    css = (ESTATICOS / "css" / "grimorios.css").read_text(encoding="utf-8")
    bloque = re.search(rf':root\[data-grimorio="{nombre}"\] \{{(.*?)\}}', css, re.S)[1]
    return dict(re.findall(r"--([\w-]+): (#[0-9A-Fa-f]{6})\b", bloque))


def luz(color):
    partes = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [p / 12.92 if p <= .04045 else ((p + .055) / 1.055) ** 2.4 for p in partes]
    return .2126 * r + .7152 * g + .0722 * b


def contraste(uno, otro):
    alta, baja = sorted((luz(uno), luz(otro)), reverse=True)
    return (alta + .05) / (baja + .05)


class Grimorios(TestCase):
    def setUp(self):
        cache.clear()

    def test_se_elige_en_todas_las_paginas(self):
        for ruta in PAGINAS:
            with self.subTest(ruta):
                pagina = self.client.get(ruta).content.decode()
                self.assertEqual(pagina.count('class="lomo"'), 6)
                self.assertEqual(pagina.count("data-abre-estanteria"), 1)
                self.assertIn("css/grimorios.css", pagina)

    def test_el_color_se_pone_antes_de_pintar(self):
        """Sin defer y en la cabeza: la página no parpadea en claro."""
        cabeza = self.client.get("/").content.decode().split("</head>")[0]
        self.assertRegex(cabeza, r'<script src="[^"]*grimorio\.js"></script>')

    def test_los_textos_se_leen_en_cada_grimorio(self):
        for nombre in NUEVOS:
            p = paleta(nombre)
            for texto in ("tinta", "cuero", "granate", "error"):
                for fondo in ("pergamino", "papel"):
                    with self.subTest(nombre, texto=texto, fondo=fondo):
                        self.assertGreaterEqual(contraste(p[texto], p[fondo]), 4.5)
            for fondo in ("sello", "sello-vivo"):
                with self.subTest(nombre, fondo=fondo):
                    self.assertGreaterEqual(contraste(p["sobre"], p[fondo]), 4.5)

    def test_cada_grimorio_tiene_su_fondo(self):
        codigo = (ESTATICOS / "fondo.js").read_text(encoding="utf-8")
        for nombre in ["atlas", *NUEVOS]:
            self.assertRegex(codigo, rf"\n    {nombre}: \{{ escala")
        self.assertIn("comandantes/fondo.js", self.client.get("/").content.decode())

    def test_cada_grimorio_llega_a_su_manera(self):
        codigo = (ESTATICOS / "pase.js").read_text(encoding="utf-8")
        for nombre in ["atlas", *NUEVOS]:
            self.assertRegex(codigo, rf"\n    {nombre}: `")
        for ruta in PAGINAS:
            self.assertRegex(self.client.get(ruta).content.decode(), r"(?s)fondo\.js.*pase\.js")

    def test_se_explica_que_es_un_grimorio(self):
        self.assertContains(self.client.get("/"), "El grimorio es el libro en el que lees el Atlas", count=1)

    def test_cada_grimorio_tiene_sus_marcadores(self):
        css = (ESTATICOS / "css" / "marcadores.css").read_text(encoding="utf-8")
        formas = [re.search(rf'\[data-grimorio="{n}"\] \.marca \{{\s*--forma: (.*?);', css)[1] for n in NUEVOS]
        self.assertEqual(len(set(formas)), len(NUEVOS))
        for clave in ("estilo", "habilidad", "mecanica", "raza", "pareja"):
            self.assertIn(f"capitulo-{clave}.svg", css)
            self.assertTrue((ESTATICOS / "fondo" / f"capitulo-{clave}.svg").exists())
        self.assertContains(self.client.get("/glosario"), "css/marcadores.css")

    def test_el_fondo_se_puede_parar(self):
        self.assertContains(self.client.get("/"), 'class="fondo-vivo"', count=1)

    def test_cada_interrogante_va_unido_a_su_boton(self):
        pagina = self.client.get("/").content.decode()
        for ruta, pista in (("/partida", "pista-partida"), ("/glosario", "pista-glosario")):
            grupo = next(g for g in pagina.split('class="con-ayuda"')[1:] if f'href="{ruta}"' in g.split("</button>")[0])
            self.assertIn(f'aria-describedby="{pista}"', grupo.split("</button>")[0])

    def test_sin_estilos_en_linea(self):
        """La política de seguridad los bloquearía."""
        self.assertNotIn("style=", self.client.get("/").content.decode())
