from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.test import Client, TestCase
from django.utils import timezone

from comandantes import explicaciones, importacion, votos
from comandantes.curiosidades import curiosidades, del_color
from comandantes.documento import documento
from comandantes.estilos import ESTILOS
from comandantes.memoria import cache
from comandantes.models import Carta, Popularidad, Rasgo, Voto

from .cartas import carta


class ConCartas(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def importar(self, *cartas):
        importacion.importar_cartas(list(cartas))

    def de(self, nombre):
        return Carta.objects.get(nombre_en=nombre)

    def con_estilos(self, nombre, *claves):
        suya = self.de(nombre)
        for clave in claves:
            suya.rasgos.add(Rasgo.objects.get_or_create(grupo="estilo", clave=clave)[0])
        return suya


class Explicaciones(ConCartas):
    def explica(self, clave, texto, nombre="Ana, la Sabia"):
        return explicaciones.explicar(Carta(nombre_en=nombre, texto_en=texto), clave)

    def test_dice_el_papel_de_la_carta(self):
        self.assertIn("sin gastar maná", self.explica("aristocrats", "Pay 1 life, Sacrifice another creature: Draw a card."))
        self.assertNotIn("sin gastar maná", self.explica("aristocrats", "{2}, Sacrifice another creature: Draw a card."))
        self.assertIn("conecta un golpe", self.explica("voltron", "Whenever Ana deals combat damage to a player, draw a card."))

    def test_que_vacie_la_biblioteca_ajena_no_es_vaciar_la_tuya(self):
        self.assertNotIn("tus propias", self.explica("mill", "Whenever Ana deals combat damage to a player, that player mills a card."))
        self.assertIn("tus propias", self.explica("mill", "When Ana enters, mill four cards."))

    def test_no_dice_lo_contrario_de_la_carta(self):
        casos = (
            ("voltron", "Ana can't be the target of Aura spells.", "Pide auras"),
            ("voltron", "When Ana enters, choose flying, double strike, or haste.", "dos veces"),
            ("tokens", "{G}: Target opponent creates a 1/1 green Hippo creature token.", "pagues su habilidad"),
            ("reanimator", "Whenever a land is put into a graveyard from the battlefield, create a token.", "una y otra vez"),
            ("control", "{1}: Exile up to one other target permanent you control.", "amenazas"),
            ("tribal", "Flip a coin for each creature that isn't a Demon.", "Sus números"),
            ("combo", "Whenever Ana deals combat damage to a player, that player loses the game.", "remate"),
        )
        for clave, texto, falso in casos:
            self.assertNotIn(falso, self.explica(clave, texto), texto)

    def test_el_tribal_dice_que_tipos(self):
        for clave, nombre in (("elf", "Elfo"), ("warrior", "Guerrero"), ("ally", "Aliado"), ("equipment", "Equipo")):
            Rasgo.objects.create(grupo="raza", clave=clave, nombre_en=clave.capitalize(), nombre_es=nombre)
        texto = "Other Elves and Warriors you control get +1/+1. Attach an Equipment."
        self.assertIn("Tipos que nombra: Elfo y Guerrero.", self.explica("tribal", texto))
        self.assertIn("Tipo que nombra: Aliado.", self.explica("tribal", "Allies you control have haste."))
        self.assertNotIn("nombra", self.explica("tribal", "Choose a creature type."))
        self.assertNotIn("nombra", self.explica("tribal", "Other non-Elf creatures you control get +1/+1."))

    def test_ningun_estilo_se_queda_sin_palabras(self):
        for clave in ESTILOS:
            self.assertTrue(self.explica(clave, "Flying"), clave)

    def test_manda_lo_escrito_a_mano(self):
        self.assertIn("lealtad", self.explica("superfriends", "Proliferate.", "Atraxa, Praetors' Voice"))

    def test_lo_escrito_a_mano_es_valido(self):
        for nombre, suyo in explicaciones.a_mano().items():
            self.assertLessEqual(set(suyo) - {"principal"}, set(ESTILOS), nombre)
            self.assertIn(suyo.get("principal", "voltron"), ESTILOS, nombre)


class Curiosidades(ConCartas):
    def test_si_no_hay_nada_raro_no_dice_nada(self):
        self.importar(*(carta(f"Ana {n}") for n in range(5)))
        self.assertEqual(curiosidades(self.de("Ana 1")), [])

    def test_un_estilo_unico_en_su_color(self):
        self.importar(*(carta(f"Ana {n}") for n in range(20)))
        self.assertEqual(curiosidades(self.con_estilos("Ana 1", "mill", "caos")),
                         ["De los 20 comandantes monoverdes, ningún otro reúne Chaos y Mill."])
        self.con_estilos("Ana 2", "mill", "caos")
        cache.clear()
        self.assertEqual(curiosidades(self.de("Ana 1")), ["De los 20 comandantes monoverdes, solo Ana 2 también reúne Chaos y Mill."])

    def test_nombres_de_color(self):
        self.assertEqual([del_color(c) for c in ("", "B", "BR", "WUBRG")],
                         ["comandantes incoloros", "comandantes mononegros", "comandantes Rakdos", "comandantes de cinco colores"])


class Encajar(ConCartas):
    def test_entiende_como_se_dice_en_la_mesa(self):
        self.importar(carta("Bo", type_line="Legendary Creature — Dragon"))
        for texto, clave in {
            "veneno": "alt-win", "Superamigos!": "superfriends", "contadores +1/+1": "contadores", "a base de sacrificios": "aristocrats",
            "Aristocrts": "aristocrats", "robo criaturas a los demás": "robo", "robar criaturas": "theft", "group hug": "group-hug",
            "dragones": "tribal", "sobre todo combo y control": "combo", "lo uso de posavasos": "",
        }.items():
            with self.subTest(texto):
                self.assertEqual(votos.encajar(texto), clave)


class Pagina(ConCartas):
    RUTA = "/comandante/lider-la-primera"

    def setUp(self):
        super().setUp()
        self.importar(carta("Líder, la Primera", oracle_id="11111111-1111-1111-1111-111111111111"), carta("Otra"))
        self.carta = self.con_estilos("Líder, la Primera", "tokens")

    def votar(self, ip="1.1.1.1", **datos):
        return self.client.post(self.RUTA, datos, REMOTE_ADDR=ip)

    def test_se_abre_y_se_llega_desde_los_resultados(self):
        self.assertContains(self.client.get("/?nombre=primera"), f'href="{self.RUTA}"')
        self.assertRedirects(self.client.get(f"/comandante?carta={self.carta.oracle_id}"), self.RUTA)
        pagina = self.client.get(self.RUTA)
        self.assertContains(pagina, "Por qué se juega así")
        self.assertContains(pagina, "/glosario?tipo=estilo&amp;q=Tokens")
        for vacio in ("¿Se juega mucho?", "Lo que no se ve"):
            self.assertNotContains(pagina, vacio)

    def test_no_existe(self):
        for ruta in ("/comandante/nadie", "/comandante", "/comandante?carta=x"):
            self.assertEqual(self.client.get(ruta).status_code, 404, ruta)

    def test_sale_en_el_mapa(self):
        self.assertContains(self.client.get("/sitemap.xml"), f"<loc>http://testserver{self.RUTA}</loc>")

    def test_popularidad(self):
        Popularidad.objects.create(puesto=1, primera=self.de("Otra"), mazos=9)
        Popularidad.objects.create(puesto=2, primera=self.carta, mazos=1)
        pagina = self.client.get(self.RUTA)
        self.assertContains(pagina, "Es el nº 2 en torneos cEDH, con 1 mazo en")
        self.assertContains(pagina, "De los comandantes monoverdes, solo tiene por delante a Otra.")

    def test_votar_y_cambiar_de_idea(self):
        self.assertRedirects(self.votar(estilo="mill"), f"{self.RUTA}#votos", fetch_redirect_response=False)
        self.votar(estilo="tokens")
        self.assertEqual([v.estilo for v in Voto.objects.all()], ["tokens"])
        self.assertContains(self.client.get(self.RUTA, REMOTE_ADDR="1.1.1.1"), "Tu voto: <b>Tokens</b>")

    def test_porcentajes_solo_con_bastantes_votos(self):
        for n in range(9):
            self.votar(f"2.2.2.{n}", estilo="mill")
        self.assertContains(self.client.get(self.RUTA), "9 votos por ahora")
        self.votar("2.2.2.99", estilo="tokens")
        pagina = self.client.get(self.RUTA)
        self.assertContains(pagina, "90 %")
        self.assertContains(pagina, "10 %")

    def test_escrito_a_mano(self):
        self.votar(texto="con mis zombis de pega y fichas")
        self.assertEqual(Voto.objects.get().estilo, "tokens")
        self.votar("3.3.3.3", texto="posavasos <b>")
        self.assertEqual(Voto.objects.get(estilo="").texto, "posavasos <b>")
        self.assertNotContains(self.client.get(self.RUTA), "posavasos")
        self.assertIn(r"> posavasos \<b\>", documento())

    def test_lo_que_no_vale(self):
        for datos in ({}, {"texto": "x"}, {"estilo": "nada"}, {"texto": "entra en casino.com"}, {"texto": "a b " * 30}):
            self.assertEqual(self.votar(**datos).status_code, 400, datos)
        self.votar(estilo="mill", web="soy un bot")
        self.assertFalse(Voto.objects.exists())
        self.assertEqual(Client(enforce_csrf_checks=True).post(self.RUTA, {"estilo": "mill"}).status_code, 403)

    def test_limite_por_persona(self):
        otra = self.de("Otra")
        self.votar(estilo="mill")
        limite, votos.POR_PERSONA = votos.POR_PERSONA, 1
        self.addCleanup(setattr, votos, "POR_PERSONA", limite)
        self.assertEqual(self.client.post("/comandante/otra", {"estilo": "mill"}, REMOTE_ADDR="1.1.1.1").status_code, 429)
        self.assertEqual(self.votar(estilo="combo").status_code, 302)
        self.assertFalse(otra.votos.exists())

    def test_cada_noche_se_olvida_quien_y_se_releen_los_raros(self):
        ayer = timezone.localdate() - timedelta(days=1)
        Voto.objects.create(carta=self.carta, texto="veneno", huella="abc", dia=ayer)
        call_command("limpiar_sugerencias", stdout=StringIO())
        voto = Voto.objects.get()
        self.assertEqual((voto.estilo, voto.huella), ("alt-win", ""))

    def test_el_documento_avisa_de_estilos_que_faltan(self):
        for n in range(3):
            self.votar(f"4.4.4.{n}", estilo="mill")
        self.assertIn("mill 3 (no lo tiene)", documento())
