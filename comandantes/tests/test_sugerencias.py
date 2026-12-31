from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client, TestCase
from django.utils import timezone

from comandantes import importacion, sugerencias
from comandantes.documento import documento
from comandantes.memoria import cache
from comandantes.models import Carta, Envio, Rasgo, Sugerencia
from comandantes.temas import basura, clasificar, limpiar

from .cartas import carta


class Temas(TestCase):
    def test_reconoce_de_que_trata(self):
        for texto, tema in {
            "El buscador no funciona en el móvil": "error",
            "Quitaría algún filtro de la búsqueda": "buscador",
            "El fondo del grimorio oscuro cansa la vista": "diseno",
            "Me falta algún comandante en el estilo Voltron": "estilos",
            "Podríais añadir un contador de vidas para la partida": "idea",
            "Me gustaría ver el precio de las cartas": "idea",
            "Vendo una bicicleta casi nueva, muy barata": "dudosa",
            "": "dudosa",
        }.items():
            with self.subTest(texto):
                self.assertEqual(clasificar(texto), tema)

    def test_nombrar_una_carta_ya_es_hablar_de_magic(self):
        importacion.importar_cartas([carta("Krenko, Mob Boss")])
        self.assertNotEqual(clasificar("krenko es muy divertido"), "dudosa")
        self.assertEqual(clasificar("krenkolandia es muy divertida"), "dudosa")

    def test_basura(self):
        for malo in ("mira https://malo.example", "entra en casino.com ya", "holaaaaaaaa que tal", "🙂🙂🙂🙂 !!!! ????",
                     "compra compra compra compra compra", "x" * 41):
            self.assertTrue(basura(malo), malo)
        for bueno in ("Me gusta la web. Pondría más cartas", "Atraxa, Praetors' Voice no es Voltron", "Un 10/10, ¡genial!"):
            self.assertIsNone(basura(bueno), bueno)

    def test_limpia_lo_invisible(self):
        self.assertEqual(limpiar("  hola\x00\u202e \r\n\n que\u200b  tal "), "hola que tal")


class Enviar(TestCase):
    def setUp(self):
        cache.clear()
        importacion.importar_cartas([carta("Lider", oracle_id="11111111-1111-1111-1111-111111111111")])
        self.carta = Carta.objects.get()

    def general(self, texto="El buscador podría recordar los filtros", ip="1.1.1.1", **mas):
        return self.client.post("/sugerencias", {"sobre": "general", "texto": texto} | mas, REMOTE_ADDR=ip)

    def de_carta(self, ip="1.1.1.1", **mas):
        datos = {"sobre": "carta", "carta": self.carta.oracle_id, "motivo": "juego", "estilo": "voltron"}
        return self.client.post("/sugerencias", datos | mas, REMOTE_ADDR=ip)

    def test_general(self):
        self.assertRedirects(self.general(), "/sugerencias?gracias=1")
        s = Sugerencia.objects.get()
        self.assertEqual((s.tema, s.carta, s.texto), ("buscador", None, "El buscador podría recordar los filtros"))
        self.assertContains(self.client.get("/sugerencias?gracias=1"), "Gracias")

    def test_de_una_carta(self):
        self.assertEqual(self.de_carta().status_code, 302)
        s = Sugerencia.objects.get()
        self.assertEqual((s.carta, s.motivo, s.estilo, s.tema), (self.carta, "juego", "voltron", "estilos"))

    def test_vale_el_nombre_escrito(self):
        self.assertEqual(self.de_carta(carta="", comandante="lider").status_code, 302)
        self.assertContains(self.de_carta(carta="", comandante="nadie"), "No encuentro", status_code=400)
        self.assertContains(self.de_carta(carta="no-vale", comandante=""), "Elige un comandante", status_code=400)

    def test_lo_que_falta_se_dice_y_no_se_pierde_lo_escrito(self):
        self.assertContains(self.general("corto"), "al menos", status_code=400)
        self.assertContains(self.general("a b " * 200), "500", status_code=400)
        self.assertContains(self.general("mira en malo.com esta carta"), "mira en malo.com esta carta", status_code=400)
        self.assertContains(self.de_carta(motivo="inventado"), "Elige qué pasa", status_code=400)
        self.assertContains(self.de_carta(estilo="inventado"), "Elige un estilo", status_code=400)
        self.assertContains(self.de_carta(motivo="dato"), "Cuéntanos", status_code=400)
        self.assertEqual(Sugerencia.objects.count(), 0)

    def test_el_estilo_tiene_que_cambiar_algo(self):
        self.assertContains(self.de_carta(motivo="sobra"), "no aparece", status_code=400)
        self.carta.rasgos.add(Rasgo.objects.create(grupo="estilo", clave="voltron", nombre_en="Voltron"))
        self.assertContains(self.de_carta(), "Ya aparece", status_code=400)
        self.assertEqual(self.de_carta(motivo="sobra").status_code, 302)

    def test_el_campo_trampa_no_guarda_nada(self):
        self.assertRedirects(self.general(web="http://x"), "/sugerencias?gracias=1")
        self.assertEqual(Sugerencia.objects.count(), 0)

    def test_repetir_lo_mismo_no_suma(self):
        self.de_carta()
        self.assertEqual(self.de_carta().status_code, 302)
        self.assertEqual(Sugerencia.objects.count(), 1)
        self.de_carta(ip="2.2.2.2")
        self.assertEqual(Sugerencia.objects.count(), 2)

    def test_tres_al_dia_por_persona(self):
        for n in range(3):
            self.assertEqual(self.general(f"Una idea para la web número {n}").status_code, 302)
        self.assertContains(self.general("Otra idea más para la web"), "Otra idea más para la web", status_code=429)
        self.assertEqual(self.general("Otra idea más para la web", ip="2.2.2.2").status_code, 302)
        manana = timezone.now() + timedelta(days=1)
        with patch("django.utils.timezone.now", return_value=manana):
            self.assertEqual(self.general("Otra idea más para la web").status_code, 302)

    def test_ipv6_de_la_misma_casa(self):
        for n in range(3):
            self.general(f"Una idea para la web número {n}", ip=f"2001:db8:1:1::{n + 1}")
        self.assertEqual(self.general("Otra idea para la web", ip="2001:db8:1:1::ffff").status_code, 429)

    def test_tope_del_dia_entre_todos(self):
        with patch.object(sugerencias, "MAXIMO_DIA", 2):
            for n in (1, 2):
                self.general(ip=f"1.1.1.{n}")
            self.assertEqual(self.general(ip="1.1.1.3").status_code, 429)

    def test_no_se_guarda_la_ip(self):
        self.general(ip="9.8.7.6")
        self.assertNotIn("9.8.7.6", str(list(Envio.objects.values()) + list(Sugerencia.objects.values())))

    def test_lo_escrito_nunca_es_codigo(self):
        texto = "<script>alert(1)</script> en la carta"
        pagina = self.general(texto, sobre="carta")
        self.assertNotContains(pagina, "<script>alert(1)", status_code=400)

    def test_hace_falta_el_permiso_de_la_pagina(self):
        respuesta = Client(enforce_csrf_checks=True).post("/sugerencias", {"sobre": "general", "texto": "x" * 20})
        self.assertContains(respuesta, "css/base.css", status_code=403)

    def test_caducan(self):
        self.general("Vendo una bicicleta casi nueva, muy barata")
        self.general()
        Sugerencia.objects.update(fecha=timezone.now() - timedelta(days=31))
        Envio.objects.update(dia=timezone.localdate() - timedelta(days=1))
        call_command("limpiar_sugerencias")
        self.assertEqual(list(Sugerencia.objects.values_list("tema", flat=True)), ["buscador"])
        self.assertEqual(Envio.objects.count(), 0)


class Pagina(TestCase):
    def setUp(self):
        cache.clear()

    def test_dos_pestanas(self):
        self.assertContains(self.client.get("/sugerencias"), 'maxlength="500"')
        self.assertContains(self.client.get("/sugerencias?sobre=carta"), 'maxlength="300"')

    def test_llega_con_el_comandante_puesto(self):
        importacion.importar_cartas([carta("Lider", oracle_id="11111111-1111-1111-1111-111111111111")])
        ficha = self.client.get("/?nombre=lider")
        self.assertContains(ficha, "/sugerencias?carta=11111111-1111-1111-1111-111111111111")
        pagina = self.client.get("/sugerencias?carta=11111111-1111-1111-1111-111111111111")
        self.assertContains(pagina, 'value="Lider"')
        self.assertEqual(self.client.get("/sugerencias?carta=xx").status_code, 200)

    def test_se_llega_desde_el_pie(self):
        self.assertContains(self.client.get("/glosario"), 'href="/sugerencias"')


class Leerlas(TestCase):
    def setUp(self):
        importacion.importar_cartas([carta("Lider"), carta("Otra")])
        lider, otra = Carta.objects.order_by("nombre_en")
        Sugerencia.objects.create(tema="estilos", carta=otra, motivo="sobra", estilo="combo")
        for texto in ("", "Con equipo"):
            Sugerencia.objects.create(tema="estilos", carta=lider, motivo="juego", estilo="voltron", texto=texto)
        for texto in ("Más filtros", "más filtros!", "# Título [x](http://y) <b>"):
            Sugerencia.objects.create(tema="buscador", texto=texto)
        Sugerencia.objects.create(tema="buscador", texto="Ya vista", revisada=True)

    def test_ordenado_y_con_votos(self):
        texto = documento()
        self.assertIn("**2** lo juegan en Voltron (`voltron`)", texto)
        self.assertLess(texto.index("Lider"), texto.index("Otra"))
        self.assertIn("(2 veces)", texto)
        self.assertNotIn("Ya vista", texto)

    def test_lo_escrito_no_altera_el_documento(self):
        self.assertIn(r"> \# Título \[x\]\(http://y\) \<b\>", documento())

    def test_solo_lo_descarga_quien_administra(self):
        ruta = "/admin/comandantes/sugerencia/documento/"
        self.assertEqual(self.client.get(ruta).status_code, 302)
        self.client.force_login(User.objects.create_superuser("jefe"))
        self.assertContains(self.client.get("/admin/comandantes/sugerencia/"), "Descargar documento")
        respuesta = self.client.get(ruta)
        self.assertIn("attachment", respuesta["Content-Disposition"])
        self.assertIn("Lider", respuesta.content.decode())
