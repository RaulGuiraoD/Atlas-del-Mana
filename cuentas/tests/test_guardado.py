"""Favoritos, artes y grimorio en la cuenta."""

import json
import re
from datetime import timedelta
from pathlib import Path
from unittest import mock
from uuid import UUID

from django.test import Client
from django.utils import timezone

from comandantes import importacion
from comandantes.models import Arte, Carta
from comandantes.tests.cartas import carta
from cuentas import guardado
from cuentas.models import ArteElegido, Favorito, Preferencias

from .comun import CLAVE, ConCuentas

RUTA = "/cuenta/guardado"


def uid(n):
    return str(UUID(int=n))


class Base(ConCuentas):
    @classmethod
    def setUpTestData(cls):
        importacion.importar_cartas([carta(f"Carta {n}", oracle_id=uid(n)) for n in range(1, 7)])
        for n in (1, 2):
            una = Carta.objects.get(oracle_id=uid(n))
            for m in (1, 2):
                Arte.objects.update_or_create(carta=una, ilustracion=uid(n * 100 + m), defaults={
                    "principal": m == 1, "imagen": f"https://cards.scryfall.io/{n}{m}.jpg", "coleccion": "Prueba", "fecha": "2020-01-01"})

    def setUp(self):
        super().setUp()
        self.usuario = self.crear()
        self.entrar()

    def enviar(self, cliente=None, **datos):
        datos.setdefault("cuenta", guardado.huella(self.usuario))
        return (cliente or self.client).post(RUTA, json.dumps(datos), content_type="application/json")

    def cambiar(self, *cambios, **mas):
        return self.enviar(cambios=list(cambios), **mas)

    def leer(self):
        return self.client.get(RUTA).json()

    def favoritos(self):
        return [[c["id"] for c in f["cartas"]] for f in self.leer()["favoritos"]]

    def llenar(self, cuantos):
        nuevas = [Carta(oracle_id=uid(n), nombre_en=f"N{n}", valor_mana=1, url_scryfall="https://scryfall.com/x") for n in range(1000, 1000 + cuantos)]
        Favorito.objects.bulk_create(Favorito(usuario=self.usuario, carta=c) for c in Carta.objects.bulk_create(nuevas))


def anade(*n, **mas):
    return {"tipo": "anade", "cartas": [uid(x) for x in n], **mas}


def quita(*n):
    return {"tipo": "quita", "cartas": [uid(x) for x in n]}


class Cambios(Base):
    def test_anadir_y_quitar(self):
        self.assertEqual(self.cambiar(anade(1), anade(2, 3)).json(), {"leer": False})
        self.assertEqual(self.favoritos(), [[uid(2), uid(3)], [uid(1)]])
        self.cambiar(quita(1))
        self.assertEqual(self.favoritos(), [[uid(2), uid(3)]])

    def test_lo_que_se_devuelve_sale_de_nuestras_tablas(self):
        self.cambiar(anade(1, nombre="<script>"))
        una = self.leer()["favoritos"][0]["cartas"][0]
        self.assertEqual(una, {"id": uid(1), "nombre": "Carta 1", "imagen": "https://cards.scryfall.io/x.jpg", "url": "https://scryfall.com/card/tst/1"})

    def test_una_pareja_es_la_misma_en_cualquier_orden(self):
        self.cambiar(anade(1, 2), anade(2, 1), anade(1), anade(1))
        self.assertEqual(Favorito.objects.count(), 2)
        self.cambiar(quita(2, 1))
        self.assertEqual(self.favoritos(), [[uid(1)]])

    def test_deshacer_lo_devuelve_a_su_sitio(self):
        antes = int((timezone.now() - timedelta(days=3)).timestamp() * 1000)
        self.cambiar(anade(1), anade(2, fecha=antes))
        self.assertEqual(self.favoritos(), [[uid(1)], [uid(2)]])

    def test_una_fecha_rara_es_ahora(self):
        for n, fecha in enumerate((10 ** 30, -5, "ayer", None, True, 1.5), 1):
            self.cambiar(anade(n, fecha=fecha))
        for favorito in Favorito.objects.all():
            self.assertLess(abs((timezone.now() - favorito.fecha).total_seconds()), 60)

    def test_dos_dispositivos_no_se_pisan(self):
        otro = Client()
        otro.post("/cuenta/entrar", {"login": "ana@ejemplo.com", "password": CLAVE})
        self.cambiar(anade(1))
        self.enviar(otro, cambios=[anade(2)])
        self.assertEqual(Favorito.objects.count(), 2)

    def test_tope_de_200(self):
        self.llenar(200)
        self.assertEqual(self.cambiar(anade(1)).json(), {"leer": True})
        self.assertEqual(Favorito.objects.count(), 200)
        self.assertEqual(self.cambiar(quita(1000), anade(1)).json(), {"leer": False})

    def test_una_carta_que_no_existe(self):
        self.assertEqual(self.cambiar(anade(99), anade(1)).json(), {"leer": True})
        self.assertEqual(self.favoritos(), [[uid(1)]])

    def test_artes(self):
        self.cambiar({"tipo": "arte", "carta": uid(1), "arte": uid(102)})
        self.assertEqual(self.leer()["artes"], {uid(1): {"id": uid(102), "imagen": "https://cards.scryfall.io/12.jpg", "dorso": ""}})
        self.cambiar({"tipo": "arte", "carta": uid(1), "arte": uid(202)})  # es de otra carta
        self.assertEqual(self.leer()["artes"][uid(1)]["id"], uid(102))
        self.cambiar({"tipo": "arte", "carta": uid(1), "arte": None})
        self.assertEqual(self.leer()["artes"], {})

    def test_un_arte_que_ya_no_existe_no_sale(self):
        self.cambiar({"tipo": "arte", "carta": uid(1), "arte": uid(102)})
        Arte.objects.filter(ilustracion=uid(102)).delete()
        self.assertEqual(self.leer()["artes"], {})

    def test_tope_de_artes_sale_el_mas_viejo(self):
        with mock.patch.object(guardado, "ARTES", 1):
            self.cambiar({"tipo": "arte", "carta": uid(1), "arte": uid(102)}, {"tipo": "arte", "carta": uid(2), "arte": uid(202)})
        self.assertEqual(list(self.leer()["artes"]), [uid(2)])

    def test_aspecto(self):
        self.assertIsNone(self.leer()["aspecto"])
        self.cambiar({"tipo": "aspecto", "grimorio": "abisal", "quieto": True})
        self.assertEqual(self.leer()["aspecto"], {"grimorio": "abisal", "quieto": True})
        self.cambiar({"tipo": "aspecto", "grimorio": "", "quieto": False})
        self.assertIsNone(self.leer()["aspecto"])

    def test_los_grimorios_son_los_de_la_web(self):
        codigo = (Path(guardado.__file__).parent.parent / "comandantes/static/comandantes/grimorio.js").read_text(encoding="utf-8")
        self.assertEqual(tuple(re.findall(r'"(\w+)"', re.search(r"LIBROS = \[(.*?)\]", codigo)[1])), guardado.GRIMORIOS)

    def test_apunta_el_ultimo_uso(self):
        self.leer()
        Preferencias.objects.update(ultimo_uso=timezone.localdate() - timedelta(days=9))
        self.leer()
        self.assertEqual(Preferencias.objects.get().ultimo_uso, timezone.localdate())


class Suma(Base):
    def sumar(self, favoritos=(), artes=None, aspecto=None, **mas):
        return self.enviar(suma={"favoritos": list(favoritos), "artes": artes or {}, "aspecto": aspecto}, **mas)

    def test_se_suma_sin_repetir_y_en_lo_demas_manda_la_cuenta(self):
        self.cambiar(anade(1), {"tipo": "arte", "carta": uid(1), "arte": uid(102)}, {"tipo": "aspecto", "grimorio": "abisal", "quieto": False})
        respuesta = self.sumar([{"cartas": [uid(1)], "fecha": 1}, {"cartas": [uid(3), uid(2)], "fecha": 2}],
                               {uid(1): uid(101), uid(2): uid(202)}, {"grimorio": "maldito", "quieto": True}).json()
        self.assertEqual(respuesta["nuevos"], {"favoritos": [[uid(3), uid(2)]], "artes": [uid(2)], "aspecto": False})
        self.assertEqual(respuesta["fuera"], 0)
        self.assertEqual(len(respuesta["favoritos"]), 2)
        self.assertEqual({k: v["id"] for k, v in respuesta["artes"].items()}, {uid(1): uid(102), uid(2): uid(202)})
        self.assertEqual(respuesta["aspecto"]["grimorio"], "abisal")

    def test_sin_nada_en_la_cuenta_vale_lo_del_navegador(self):
        self.assertEqual(self.sumar(aspecto={"grimorio": "maldito", "quieto": True}).json()["aspecto"], {"grimorio": "maldito", "quieto": True})

    def test_dos_veces_no_suma_dos_veces(self):
        for esperados in (1, 0):
            self.assertEqual(len(self.sumar([{"cartas": [uid(1)], "fecha": 1}]).json()["nuevos"]["favoritos"]), esperados)

    def test_al_pasarse_entran_los_mas_recientes(self):
        self.llenar(199)
        ahora = int(timezone.now().timestamp() * 1000)
        respuesta = self.sumar([{"cartas": [uid(1)], "fecha": ahora - 9000}, {"cartas": [uid(2)], "fecha": ahora - 1000}]).json()
        self.assertEqual(respuesta["nuevos"]["favoritos"], [[uid(2)]])
        self.assertEqual(respuesta["fuera"], 1)


class Seguridad(Base):
    def test_sin_entrar(self):
        self.client.logout()
        self.assertEqual(self.client.get(RUTA).status_code, 401)
        self.assertEqual(self.cambiar(anade(1)).status_code, 401)
        self.assertFalse(Favorito.objects.exists())

    def test_apagadas(self):
        with self.settings(CUENTAS=False):
            self.assertEqual(self.client.get(RUTA).status_code, 404)

    def test_sin_el_permiso_de_la_pagina(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.usuario)
        self.assertEqual(self.enviar(cliente, cambios=[anade(1)]).status_code, 403)
        cliente.get(RUTA)  # al leer se da el permiso
        permiso = cliente.cookies["csrftoken"].value
        bien = cliente.post(RUTA, json.dumps({"cuenta": guardado.huella(self.usuario), "cambios": [anade(1)]}), content_type="application/json", headers={"x-csrftoken": permiso})
        self.assertEqual(bien.status_code, 200)

    def test_lo_de_otra_cuenta_no_se_mezcla(self):
        otra = self.crear("berta@ejemplo.com")
        Favorito.objects.create(usuario=otra, carta=Carta.objects.get(oracle_id=uid(1)))
        self.assertEqual(self.favoritos(), [])
        self.cambiar(quita(1))
        self.assertEqual(Favorito.objects.count(), 1)
        # Lo que quedó pendiente de otra persona no entra en esta.
        self.assertEqual(self.cambiar(anade(2), cuenta=guardado.huella(otra)).status_code, 409)
        self.assertEqual(self.favoritos(), [])

    def test_la_huella_no_dice_quien_es(self):
        self.assertRegex(guardado.huella(self.usuario), r"^[0-9a-f]{16}$")
        self.assertNotEqual(guardado.huella(self.usuario), guardado.huella(self.crear("berta@ejemplo.com")))

    def test_lo_mal_escrito_se_rechaza(self):
        malos = ["", "[]", "null", "{", "NaN", '"x"']
        for cuerpo in malos:
            self.assertEqual(self.client.post(RUTA, cuerpo, content_type="application/json").status_code, 400, cuerpo)
        for cambio in (1, {}, {"tipo": "borra"}, {"tipo": "anade"}, {"tipo": "anade", "cartas": []}, anade(1, 1), anade(1, 2, 3), {"tipo": "anade", "cartas": "x"},
                       {"tipo": "quita", "cartas": [{"a": 1}]}, {"tipo": "anade", "cartas": ["'; DROP TABLE"]}, {"tipo": "arte", "carta": [], "arte": 3},
                       {"tipo": "aspecto", "grimorio": "<b>", "quieto": False}, {"tipo": "aspecto", "grimorio": "abisal", "quieto": "no"}, {"tipo": []}):
            self.assertEqual(self.cambiar(anade(5), cambio).status_code, 400, cambio)
        for suma in (1, {}, {"favoritos": {}, "artes": {}, "aspecto": None}, {"favoritos": [], "artes": [], "aspecto": None}, {"favoritos": [[]], "artes": {}, "aspecto": None}):
            self.assertEqual(self.enviar(suma=suma).status_code, 400, suma)
        self.assertFalse(Favorito.objects.exists())  # o todo o nada

    def test_demasiado_de_una_vez(self):
        self.assertEqual(self.cambiar(*[anade(1)] * 1001).status_code, 400)
        self.assertEqual(self.cambiar(anade(1), relleno="x" * 300_000).status_code, 400)

    def test_60_por_minuto(self):
        for _ in range(60):
            self.assertEqual(self.cambiar(anade(1)).status_code, 200)
        self.assertEqual(self.cambiar(anade(1)).status_code, 429)
        self.assertEqual(self.client.get(RUTA).status_code, 200)

    def test_no_se_guarda_por_el_camino(self):
        self.assertIn("no-store", self.client.get(RUTA)["Cache-Control"])

    def test_no_hace_una_consulta_por_favorito(self):
        self.cambiar({"tipo": "arte", "carta": uid(1), "arte": uid(102)}, anade(1, 2))
        self.llenar(30)
        with self.assertNumQueries(7):
            self.leer()


class EnLaWeb(Base):
    def test_la_pagina_dice_de_quien_es(self):
        dentro = self.client.get("/favoritos").content.decode()
        self.assertIn(f'data-cuenta="{guardado.huella(self.usuario)}"', dentro)
        self.assertIn("comandantes/guardado.js", dentro)
        self.assertIn("en tu cuenta", dentro)
        fuera = Client().get("/favoritos").content.decode()
        self.assertIn('data-cuenta=""', fuera)
        self.assertIn("solo en este dispositivo", fuera)

    def test_con_las_cuentas_apagadas_todo_sigue_igual(self):
        with self.settings(CUENTAS=False):
            pagina = self.client.get("/favoritos").content.decode()
        self.assertNotIn("guardado.js", pagina)
        self.assertNotIn("data-cuenta=", pagina)
        self.assertIn("solo en este dispositivo", pagina)

    def test_al_cerrar_la_sesion_se_borra_la_copia(self):
        self.assertContains(self.client.get("/cuenta"), "data-salir")

