"""Un voto por cuenta o, sin ella, por navegador: una misma wifi no es una sola persona."""

from unittest.mock import patch

from django.test import Client

from comandantes import importacion, votos
from comandantes.models import Voto
from comandantes.tests.cartas import carta

from .comun import ConCuentas

RUTA = "/comandante/abeja"


class QuienVota(ConCuentas):
    def setUp(self):
        super().setUp()
        importacion.importar_cartas([carta("Abeja")])

    def navegador(self, correo=None):
        nuevo = Client()  # siempre desde la misma dirección
        if correo:
            nuevo.force_login(self.crear(correo))
        nuevo.get(RUTA)
        return nuevo

    def votar(self, quien, estilo="mill", **mas):
        return quien.post(RUTA, {"estilo": estilo}, **mas)

    def test_cada_cuenta_y_cada_navegador_tienen_el_suyo(self):
        todos = [self.navegador(), self.navegador(), self.navegador("ana@a.com"), self.navegador("berta@a.com")]
        for n, quien in enumerate(todos):
            self.assertNotContains(quien.get(RUTA), 'name="quitar"')
            self.votar(quien)
            self.assertEqual(Voto.objects.count(), n + 1)
            self.assertContains(quien.get(RUTA), 'name="quitar"')

    def test_la_misma_cuenta_cuenta_una_vez_en_todas_partes(self):
        ana = self.crear("ana@a.com")
        for ip in ("1.1.1.1", "2.2.2.2"):
            quien = Client()
            quien.force_login(ana)
            self.votar(quien, "tokens" if ip == "2.2.2.2" else "mill", REMOTE_ADDR=ip)
        self.assertEqual(Voto.objects.get().estilo, "tokens")

    def test_sin_cuenta_hay_un_tope_por_conexion(self):
        with patch.object(votos, "POR_CONEXION", 2):
            self.assertEqual([self.votar(self.navegador()).status_code for _ in range(3)], [302, 302, 429])
            self.assertEqual(self.votar(self.navegador("ana@a.com")).status_code, 302)
            self.assertEqual(self.votar(self.navegador(), REMOTE_ADDR="9.9.9.9").status_code, 302)

    def test_tope_de_la_conexion_entre_todos_los_comandantes(self):
        importacion.importar_cartas([carta("Abeja"), carta("Oso")])
        with patch.object(votos, "TOPE_CONEXION", 1):
            self.votar(self.navegador())
            self.assertEqual(self.navegador().post("/comandante/oso", {"estilo": "mill"}).status_code, 429)

    def test_no_queda_escrito_de_quien_es(self):
        ana = self.crear("ana@a.com")
        quien = Client()
        quien.force_login(ana)
        self.votar(quien)
        voto = Voto.objects.get()
        self.assertEqual(len(voto.huella), 64)
        self.assertNotIn(str(ana.email), str(vars(voto)))
        with patch("comandantes.votos.timezone.localdate", return_value=voto.dia.replace(year=voto.dia.year + 1)):
            votos.olvidar_huellas()
        voto.refresh_from_db()
        self.assertEqual(voto.huella, "")

    def test_el_recuerdo_del_navegador_es_de_cada_cuenta(self):
        quien = self.navegador("ana@a.com")
        self.assertRegex(quien.get(RUTA).content.decode(), r'data-quien="[0-9a-f]{16}"')
        self.assertContains(Client().get(RUTA), 'data-quien=""')
