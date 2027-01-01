"""Un voto puede llevar varios estilos: un Krenko es a la vez Tribal y Tokens."""

from django.contrib.auth.models import User
from django.test import TestCase

from comandantes import importacion, votos
from comandantes.documento import documento
from comandantes.estilos import ESTILOS
from comandantes.memoria import cache
from comandantes.models import Voto

from .cartas import carta

RUTA = "/comandante/abeja"


class VariosEstilos(TestCase):
    def setUp(self):
        cache.clear()
        importacion.importar_cartas([carta("Abeja")])

    def votar(self, *estilos, ip="1.1.1.1", **mas):
        return self.client.post(RUTA, {"estilo": estilos, **mas}, REMOTE_ADDR=ip)

    def ver(self, ip="1.1.1.1"):
        return self.client.get(RUTA, REMOTE_ADDR=ip)

    def test_hasta_cuatro_en_un_solo_voto(self):
        self.votar("tribal", "tokens")
        self.assertEqual(Voto.objects.get().estilo, "tribal,tokens")
        pagina = self.ver()
        self.assertContains(pagina, "Tu voto: <b>Tribal y Tokens</b>")
        self.assertContains(pagina, "1 voto por ahora")
        apartado = pagina.content.decode().split('id="votos"')[1].split("</section>")[0]
        self.assertEqual(apartado.count(" checked"), 2)  # para cambiarlo, sale marcado

    def test_cinco_son_demasiados(self):
        cinco = list(ESTILOS)[:5]
        self.assertEqual(self.votar(*cinco).status_code, 400)
        self.assertEqual(self.votar(*cinco[:4], texto="veneno").status_code, 400)
        self.assertFalse(Voto.objects.exists())

    def test_los_cuatro_mas_largos_caben(self):
        largos = sorted(ESTILOS, key=len)[-votos.MAXIMO_ESTILOS:]
        self.assertLessEqual(len(",".join(largos)), Voto._meta.get_field("estilo").max_length)

    def test_repetidos_e_inventados_no_cuentan(self):
        self.votar("mill", "mill", "nada", texto="molino")
        self.assertEqual(Voto.objects.get().estilo, "mill")

    def test_lo_escrito_se_suma(self):
        self.votar("tribal", texto="fichas")
        self.assertEqual(Voto.objects.get().estilo, "tribal,tokens")

    def test_lo_raro_no_se_publica_y_se_relee(self):
        self.votar("tribal", texto="posavasos")
        self.assertEqual(Voto.objects.get().estilo, "tribal")
        self.assertIn("posavasos", documento())
        self.assertNotContains(self.ver("9.9.9.9"), "posavasos")
        votos.SINONIMOS["mill"] += ",posavasos"
        self.addCleanup(votos.SINONIMOS.update, mill=votos.SINONIMOS["mill"].removesuffix(",posavasos"))
        self.assertEqual(votos.repasar(), 1)
        self.assertEqual(Voto.objects.get().estilo, "tribal,mill")
        self.assertEqual(votos.repasar(), 0)

    def test_los_porcentajes_son_de_personas(self):
        for n in range(10):
            self.votar(*(["tribal", "tokens"] if n < 5 else ["tribal"]), ip=f"2.2.2.{n}")
        filas = {f["clave"]: f["por_ciento"] for f in self.ver().context["votos"]["filas"]}
        self.assertEqual(filas, {"tribal": 100, "tokens": 50})
        self.assertContains(self.ver(), "10 votos de quienes visitan el Atlas.")
        self.assertIn("tribal 10 (no lo tiene), tokens 5 (no lo tiene)", documento())

    def test_en_admin_se_filtra_por_cada_estilo(self):
        self.votar("tribal", "tokens")
        self.client.force_login(User.objects.create_superuser("raul", "", "x"))
        self.assertContains(self.client.get("/admin/comandantes/voto/?estilo=tokens"), "tribal,tokens")
        self.assertNotContains(self.client.get("/admin/comandantes/voto/?estilo=mill"), "tribal,tokens")
