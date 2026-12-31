from types import SimpleNamespace

from django.test import SimpleTestCase, TestCase

from comandantes import estilos, importacion
from comandantes.enlaces import edhrec
from comandantes.memoria import cache
from comandantes.models import Carta

from .cartas import carta

BASE = "https://edhrec.com/commanders/"


def c(nombre, trasfondo=False, doctor=False):
    return SimpleNamespace(nombre_en=nombre, es_trasfondo=trasfondo, es_doctor=doctor)


class Direccion(SimpleTestCase):
    def test_sin_signos_ni_acentos(self):
        self.assertEqual(edhrec([c("Atraxa, Praetors' Voice")]), BASE + "atraxa-praetors-voice")
        self.assertEqual(edhrec([c("Éowyn, Shieldmaiden")]), BASE + "eowyn-shieldmaiden")
        self.assertEqual(edhrec([c("Niv-Mizzet, Parun")]), BASE + "niv-mizzet-parun")

    def test_dos_caras_solo_la_primera(self):
        self.assertEqual(edhrec([c("Tergrid, God of Fright // Tergrid's Lantern")]), BASE + "tergrid-god-of-fright")

    def test_parejas_por_orden_alfabetico(self):
        parejas = [c("Tymna the Weaver"), c("Thrasios, Triton Hero")]
        self.assertEqual(edhrec(parejas), BASE + "thrasios-triton-hero-tymna-the-weaver")

    def test_el_trasfondo_va_detras_y_el_doctor_delante(self):
        oso = [c("Raised by Giants", trasfondo=True), c("Wilson, Refined Grizzly")]
        self.assertEqual(edhrec(oso), BASE + "wilson-refined-grizzly-raised-by-giants")
        doctor = [c("Rose Tyler"), c("The Tenth Doctor", doctor=True)]
        self.assertEqual(edhrec(doctor), BASE + "the-tenth-doctor-rose-tyler")


class Resultados(TestCase):
    def setUp(self):
        cache.clear()
        importacion.importar_cartas([carta("Ave Sabia")])

    def test_cada_resultado_enlaza_a_edhrec(self):
        pagina = self.client.get("/", {"colores": "G", "mv": "any", "cantidad": "1", "estilo": "any"}).content.decode()
        self.assertIn(f'href="{BASE}ave-sabia"', pagina)
        self.assertIn("Ver en EDHREC", pagina)

    def test_la_carga_usa_los_simbolos_de_mana(self):
        pagina = self.client.get("/").content.decode()
        carga = pagina[pagina.index('class="carga"'):]
        for color in "WUBRG":
            self.assertIn(f"mana mana-{color}", carga)


class Estilos(TestCase):
    def estilos_de(self, texto, palabras):
        importacion.importar_cartas([carta("Guardián", oracle_text=texto, keywords=palabras)])
        etiquetas = [{"id": "1", "slug": "tax", "taggings": [{"oracle_id": "id-Guardián"}]}]
        importacion.importar_estilos(etiquetas, {})
        return set(Carta.objects.get().rasgos.filter(grupo="estilo").values_list("clave", flat=True))

    def test_ward_no_es_stax(self):
        self.assertNotIn("stax", self.estilos_de("Ward {2}", ["Ward"]))

    def test_ward_con_texto_de_stax_si_lo_es(self):
        texto = "Ward {2}\nYour opponents can't cast spells during your turn."
        self.assertIn("stax", self.estilos_de(texto, ["Ward"]))

    def test_hay_comandantes_de_combo_y_las_claves_existen(self):
        cambios = estilos.correcciones()
        self.assertGreaterEqual(sum("combo" in c.get("añadir", []) for c in cambios.values()), 20)
        for nombre, c in cambios.items():
            self.assertLessEqual(set(c.get("añadir", [])) | set(c.get("quitar", [])), set(estilos.ESTILOS), nombre)
