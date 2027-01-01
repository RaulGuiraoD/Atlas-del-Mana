"""Mi cuenta: guardado, cómo entras, sesiones, y descargar o borrar los datos."""

import json
import re
from datetime import timedelta
from unittest import mock

from allauth.account.models import EmailAddress
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.core import mail
from django.core.cache import cache
from django.test import Client
from django.utils import timezone

from comandantes import importacion
from comandantes.models import Arte, Carta
from comandantes.tests.cartas import carta
from cuentas.models import Aceptacion, ArteElegido, Favorito, Preferencias, Sesion

from .comun import CLAVE, ConCuentas

CORREO = "ana@ejemplo.com"
OTRO = "ana.nueva@ejemplo.com"
NUEVA = "otra frase larga y distinta"
CHROME = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140.0 Safari/537.36"
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Version/18.0 Mobile Safari/604.1"
PARTES = ("", "/tuyo", "/acceso", "/sesiones", "/datos")
SOLO_POST = ("descargar", "sesiones/cerrar", "artes/quitar")


class Base(ConCuentas):
    def setUp(self):
        super().setUp()
        self.usuario = self.crear()
        self.client = Client(headers={"user-agent": CHROME})
        self.entrar()

    def otro(self, correo=CORREO, clave=CLAVE):
        cliente = Client(headers={"user-agent": IPHONE})
        cliente.post("/cuenta/entrar", {"login": correo, "password": clave})
        return cliente

    def dentro(self, cliente):
        return cliente.get("/cuenta").status_code == 200

    def confirmar(self):
        return self.client.post("/cuenta/confirmar", {"password": CLAVE})

    def codigo_enviado(self):
        return re.search(r"^\s*(\d{3}) (\d{3})\s*$", mail.outbox[-1].body, re.M).expand(r"\1\2")


class Paginas(Base):
    def test_las_cinco_en_los_dos_idiomas(self):
        for raiz in ("", "/en"):
            for parte in PARTES:
                with self.subTest(raiz + parte):
                    pagina = self.client.get(f"{raiz}/cuenta{parte}")
                    self.assertContains(pagina, CORREO)
                    self.assertContains(pagina, 'aria-current="true"', 1)
                    self.assertIn("no-store", pagina["Cache-Control"])

    def test_sin_entrar_no_se_ven(self):
        for ruta in (*PARTES, "/correo", "/contrasena", "/borrar"):
            respuesta = Client().get(f"/cuenta{ruta}")
            self.assertEqual(respuesta.status_code, 302, ruta)
            self.assertIn("/cuenta/entrar", respuesta["Location"])
        for ruta in SOLO_POST:
            self.assertIn("/cuenta/entrar", Client().post(f"/cuenta/{ruta}")["Location"])

    def test_apagadas_no_existen(self):
        with self.settings(CUENTAS=False):
            for ruta in (*PARTES, "/correo", "/contrasena", "/borrar", "/borrada", *(f"/{r}" for r in SOLO_POST)):
                self.assertEqual(self.client.get(f"/cuenta{ruta}").status_code, 404, ruta)

    def test_lo_que_cambia_algo_solo_por_post_y_con_permiso(self):
        for ruta in SOLO_POST:
            self.assertEqual(self.client.get(f"/cuenta/{ruta}").status_code, 405, ruta)
        estricto = Client(enforce_csrf_checks=True)
        estricto.force_login(self.usuario)
        for ruta in (*SOLO_POST, "correo", "contrasena", "borrar", "salir"):
            self.assertEqual(estricto.post(f"/cuenta/{ruta}").status_code, 403, ruta)

    def test_el_correo_se_pinta_como_texto(self):
        User.objects.update(email="<b>x</b>@a.com")
        self.assertNotContains(self.client.get("/cuenta"), "<b>x</b>@a.com")


class LoGuardado(Base):
    def setUp(self):
        super().setUp()
        importacion.importar_cartas([carta("Ana"), carta("Berta")])
        self.ana, self.berta = Carta.objects.order_by("nombre_en")

    def test_cuenta_lo_que_hay(self):
        self.assertContains(self.client.get("/cuenta"), "Ningún favorito")
        Favorito.objects.create(usuario=self.usuario, carta=self.ana)
        self.assertContains(self.client.get("/cuenta"), "1 favorito<")
        Favorito.objects.create(usuario=self.usuario, carta=self.berta)
        Preferencias.objects.update_or_create(usuario=self.usuario, defaults={"grimorio": "feerico", "fondo_quieto": True})
        pagina = self.client.get("/cuenta")
        for texto in ("2 favoritos", "Feérico", "Parado"):
            self.assertContains(pagina, texto)

    def test_volver_a_los_artes_de_siempre(self):
        otra = self.crear("berta@ejemplo.com")
        for usuario in (self.usuario, otra):
            ArteElegido.objects.create(usuario=usuario, carta=self.ana, arte="x")
        self.assertRedirects(self.client.post("/cuenta/artes/quitar"), "/cuenta/tuyo#guardado", fetch_redirect_response=False)
        self.assertEqual(ArteElegido.objects.get().usuario, otra)


class Contrasena(Base):
    def cambiar(self, actual=CLAVE, nueva=NUEVA):
        return self.client.post("/cuenta/contrasena", {"oldpassword": actual, "password1": nueva})

    def test_cambia_cierra_las_demas_y_avisa(self):
        movil = self.otro()
        self.assertRedirects(self.cambiar(), "/cuenta/acceso#acceso", fetch_redirect_response=False)
        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.check_password(NUEVA))
        self.assertTrue(self.dentro(self.client))
        self.assertFalse(self.dentro(movil))
        self.assertEqual(Sesion.objects.count(), 1)
        self.assertEqual(Session.objects.count(), 1)
        self.assertEqual((mail.outbox[-1].to, mail.outbox[-1].subject), ([CORREO], "Has cambiado tu contraseña"))
        self.assertContains(self.client.get("/cuenta/acceso"), "Cambiada hoy")

    def test_pide_la_de_ahora(self):
        self.assertContains(self.cambiar(actual="no es esta"), "no es correcta")
        self.assertFalse(mail.outbox)

    def test_no_vale_una_floja(self):
        for clave in ("corta", "1234567890", "x" * 129):
            self.assertEqual(self.cambiar(nueva=clave).status_code, 200)
        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.check_password(CLAVE))

    def test_no_se_puede_adivinar_probando(self):
        for _ in range(5):
            self.cambiar(actual="mala")
        self.assertEqual(self.cambiar().status_code, 429)


class Correo(Base):
    def pedir(self, correo=OTRO):
        return self.client.post("/cuenta/correo", {"email": correo})

    def verificar(self, numero=None):
        return self.client.post("/cuenta/verificar", {"code": numero or self.codigo_enviado()})

    def test_antes_hay_que_confirmar_quien_eres(self):
        self.assertIn("/cuenta/confirmar", self.client.get("/cuenta/correo")["Location"])
        self.assertIn("/cuenta/confirmar", self.pedir()["Location"])
        self.assertFalse(mail.outbox)

    def test_no_cambia_hasta_escribir_el_codigo(self):
        self.confirmar()
        self.assertRedirects(self.pedir(), "/cuenta/verificar")
        self.assertEqual(mail.outbox[-1].to, [OTRO])
        self.assertNotIn("7 días", mail.outbox[-1].body)  # eso es para cuentas nuevas
        self.assertContains(self.client.get("/cuenta/acceso"), CORREO)
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.email, CORREO)

        self.assertRedirects(self.verificar(), "/cuenta/acceso#acceso", fetch_redirect_response=False)
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.email, OTRO)
        self.assertEqual(EmailAddress.objects.get().email, OTRO)
        self.assertEqual({tuple(m.to) for m in mail.outbox[1:]}, {(CORREO,), (OTRO,)})
        for aviso in mail.outbox[1:]:
            self.assertIn("Has cambiado el correo", aviso.subject)
        self.assertTrue(self.dentro(self.otro(OTRO)))

    def test_codigo_mal_tres_veces(self):
        self.confirmar()
        self.pedir()
        malo = "000000" if self.codigo_enviado() != "000000" else "111111"
        for _ in range(3):
            self.verificar(malo)
        self.verificar()
        self.assertEqual(EmailAddress.objects.get().email, CORREO)
        self.assertTrue(self.dentro(self.client))

    def test_no_dice_si_ese_correo_tiene_cuenta(self):
        self.crear("berta@ejemplo.com")
        vistas = []
        for correo in ("berta@ejemplo.com", "nadie@ejemplo.com"):
            cache.clear()
            self.confirmar()
            respuesta = self.pedir(correo)
            pagina = self.client.get("/cuenta/verificar").content.decode()
            vistas.append((respuesta.status_code, respuesta["Location"], re.sub(r'value="\w{64}"', "", pagina).replace(correo, "")))
        self.assertEqual(*vistas)

    def test_ni_con_el_codigo_se_quita_a_otra_cuenta(self):
        self.crear("berta@ejemplo.com")
        self.confirmar()
        self.pedir("berta@ejemplo.com")
        self.assertContains(self.verificar(), "ya es de otra cuenta")
        self.assertEqual(EmailAddress.objects.get(email="berta@ejemplo.com").user.email, "berta@ejemplo.com")
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.email, CORREO)

    def test_el_mismo_correo(self):
        self.confirmar()
        self.assertContains(self.pedir(CORREO), "Ya es el correo de tu cuenta")

    def test_la_confirmacion_dura_cinco_minutos(self):
        self.confirmar()
        self.assertEqual(self.client.get("/cuenta/correo").status_code, 200)
        dentro_de_seis = (timezone.now() + timedelta(minutes=6)).timestamp()
        with mock.patch("allauth.account.internal.flows.reauthentication.time.time", return_value=dentro_de_seis):
            self.assertEqual(self.client.get("/cuenta/correo").status_code, 302)


class Sesiones(Base):
    def test_salen_las_abiertas_y_cual_es_esta(self):
        self.otro()
        pagina = self.client.get("/cuenta/sesiones")
        for texto in ("Chrome en Windows", "Safari en iPhone", "Este dispositivo", "Otro dispositivo"):
            self.assertContains(pagina, texto)
        self.assertContains(self.client.get("/en/cuenta/sesiones"), "Safari on iPhone")
        self.assertNotContains(pagina, self.client.session.session_key)

    def test_cerrar_una(self):
        movil, tele = self.otro(), self.otro()
        fila = Sesion.objects.get(clave=movil.session.session_key)
        self.assertRedirects(self.client.post("/cuenta/sesiones/cerrar", {"sesion": fila.pk}), "/cuenta/sesiones#sesiones", fetch_redirect_response=False)
        self.assertEqual([self.dentro(c) for c in (movil, tele, self.client)], [False, True, True])

    def test_cerrar_las_demas(self):
        movil, tele = self.otro(), self.otro()
        self.client.post("/cuenta/sesiones/cerrar", {"sesion": "otras"})
        self.assertEqual([self.dentro(c) for c in (movil, tele, self.client)], [False, False, True])
        self.assertEqual(Sesion.objects.count(), 1)

    def test_no_se_cierran_las_de_otra_cuenta(self):
        self.crear("berta@ejemplo.com")
        berta = self.otro("berta@ejemplo.com")
        fila = Sesion.objects.get(clave=berta.session.session_key)
        for cual in (fila.pk, "otras", "0", "x", "", "9" * 40):
            self.client.post("/cuenta/sesiones/cerrar", {"sesion": cual})
        self.assertTrue(self.dentro(berta))
        self.assertNotContains(self.client.get("/cuenta/sesiones"), "iPhone")

    def test_al_salir_se_va_de_la_lista(self):
        self.otro().post("/cuenta/salir")
        self.assertEqual(Sesion.objects.count(), 1)

    def test_recuperar_la_contrasena_las_cierra_todas(self):
        desconocido = Client()
        desconocido.post("/cuenta/recuperar", {"email": CORREO})
        enlace = re.search(r"https?://[^/]+(/cuenta/nueva/\S+)", mail.outbox[-1].body)[1]
        desconocido.post(desconocido.get(enlace)["Location"], {"password1": NUEVA})
        self.assertFalse(self.dentro(self.client))
        self.assertTrue(self.dentro(desconocido))
        self.assertEqual(Sesion.objects.count(), 1)

    def test_una_caducada_no_sale(self):
        self.otro()
        Session.objects.exclude(session_key=self.client.session.session_key).update(expire_date=timezone.now() - timedelta(days=1))
        self.assertNotContains(self.client.get("/cuenta/sesiones"), "iPhone")

    def test_apunta_el_ultimo_uso(self):
        Sesion.objects.update(ultimo_uso=timezone.now() - timedelta(days=2))
        self.client.get("/cuenta/guardado")
        self.assertLess(timezone.now() - Sesion.objects.get().ultimo_uso, timedelta(minutes=1))


class Descargar(Base):
    def test_primero_se_confirma(self):
        respuesta = self.client.post("/cuenta/descargar")
        self.assertIn("/cuenta/confirmar", respuesta["Location"])
        vuelta = self.client.post(respuesta["Location"], {"password": CLAVE, "next": "/cuenta/datos?confirmado=1"})
        self.assertRedirects(vuelta, "/cuenta/datos?confirmado=1", fetch_redirect_response=False)
        self.assertContains(self.client.get("/cuenta/datos?confirmado=1"), "Ya puedes descargar")

    def test_decirlo_en_la_direccion_no_basta(self):
        self.assertNotContains(self.client.get("/cuenta/datos?confirmado=1"), "Ya puedes descargar")

    def test_lleva_todo_lo_suyo_y_nada_mas(self):
        importacion.importar_cartas([carta("Ana"), carta("Berta")])
        ana, berta = Carta.objects.order_by("nombre_en")
        Favorito.objects.create(usuario=self.usuario, carta=ana, segunda=berta)
        Favorito.objects.create(usuario=self.crear("berta@ejemplo.com"), carta=berta)
        Arte.objects.update_or_create(carta=ana, ilustracion="i", defaults={"principal": False, "imagen": "https://cards.scryfall.io/a.jpg", "coleccion": "Prueba", "fecha": "2020-01-01"})
        ArteElegido.objects.create(usuario=self.usuario, carta=ana, arte="i")
        Aceptacion.objects.create(usuario=self.usuario, version=1)
        self.confirmar()
        respuesta = self.client.post("/cuenta/descargar")
        self.assertIn("attachment", respuesta["Content-Disposition"])
        self.assertIn("no-store", respuesta["Cache-Control"])
        datos = json.loads(respuesta.content)
        self.assertEqual(datos["correo"], CORREO)
        self.assertEqual([f["cartas"] for f in datos["favoritos"]], [["Ana", "Berta"]])
        self.assertEqual(datos["artes"][0]["carta"], "Ana")
        self.assertEqual(datos["sesiones"][0]["navegador"], "Chrome en Windows")
        self.assertEqual(datos["condiciones_aceptadas"][0]["version"], 1)
        texto = respuesta.content.decode()
        for secreto in (self.usuario.password, self.client.session.session_key, self.usuario.username, "berta@"):
            self.assertNotIn(secreto, texto)


class Borrar(Base):
    def borrar(self, clave=CLAVE, **mas):
        return self.client.post("/cuenta/borrar", {"password": clave, **mas})

    def test_no_deja_nada_y_avisa(self):
        importacion.importar_cartas([carta("Ana")])
        Favorito.objects.create(usuario=self.usuario, carta=Carta.objects.get())
        Aceptacion.objects.create(usuario=self.usuario, version=1)
        movil = self.otro()
        self.crear("berta@ejemplo.com")
        berta = self.otro("berta@ejemplo.com")
        self.assertRedirects(self.borrar(), "/cuenta/borrada")
        self.assertEqual(User.objects.get().email, "berta@ejemplo.com")
        for modelo in (Favorito, Aceptacion):
            self.assertFalse(modelo.objects.exists(), modelo)
        self.assertEqual(EmailAddress.objects.count(), 1)
        self.assertEqual(Sesion.objects.count(), 1)
        self.assertEqual([self.dentro(c) for c in (self.client, movil, berta)], [False, False, True])
        self.assertEqual((mail.outbox[-1].to, mail.outbox[-1].subject), ([CORREO], "Has borrado tu cuenta"))
        self.assertNotIn("/cuenta/recuperar", mail.outbox[-1].body)

    def test_pide_la_contrasena(self):
        for clave in ("", "no es esta"):
            self.assertEqual(self.borrar(clave).status_code, 200)
        self.assertTrue(User.objects.exists())

    def test_no_se_puede_adivinar_probando(self):
        for n in range(6):
            self.borrar(f"mala {n}")
        self.borrar()
        self.assertTrue(User.objects.exists())

    def test_dejar_una_copia_en_el_dispositivo(self):
        respuesta = self.borrar(copia="on")
        self.assertRedirects(respuesta, "/cuenta/borrada?copia=1")
        self.assertContains(self.client.get("/cuenta/borrada?copia=1"), 'data-borrada="copia"')
        self.assertContains(self.client.get("/cuenta/borrada"), 'data-borrada=""')

    def test_se_puede_volver_a_crear_con_el_mismo_correo(self):
        self.borrar()
        cache.clear()
        self.client.post("/cuenta/crear", {"email": CORREO, "password1": CLAVE, "acepto": "on"})
        self.client.post("/cuenta/verificar", {"code": self.codigo_enviado()})
        self.assertTrue(self.dentro(self.client))

    def test_la_de_administracion_no_se_borra_aqui(self):
        User.objects.update(is_staff=True)
        self.assertNotContains(self.client.get("/cuenta/datos"), 'href="/cuenta/borrar"')
        self.borrar()
        self.assertTrue(User.objects.exists())

    def test_si_falla_el_correo_se_borra_igual(self):
        with mock.patch("cuentas.adaptador.montar", side_effect=OSError):
            self.borrar()
        self.assertFalse(User.objects.exists())
