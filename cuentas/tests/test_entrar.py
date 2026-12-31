"""Crear la cuenta, verificar el correo, entrar y recuperar la contraseña."""

import re
from datetime import timedelta
from smtplib import SMTPException
from unittest import mock

from allauth.account.models import EmailAddress
from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import Client
from django.utils import timezone

from cuentas.models import Aceptacion, CorreosDelDia

from .comun import CLAVE, ConCuentas, codigo, poner_dos_pasos

NUEVA = "otra frase larga y distinta"
CORREO = "ana@ejemplo.com"


class Base(ConCuentas):
    def alta(self, correo=CORREO, clave=CLAVE, **mas):
        datos = {"email": correo, "password1": clave, "acepto": "on", **mas}
        return self.client.post("/cuenta/crear", {k: v for k, v in datos.items() if v is not None})

    def codigo_enviado(self):
        return re.search(r"^\s*(\d{3}) (\d{3})\s*$", mail.outbox[-1].body, re.M).expand(r"\1\2")

    def verificar(self, numero=None):
        return self.client.post("/cuenta/verificar", {"code": numero or self.codigo_enviado()})

    def dentro(self):
        return "_auth_user_id" in self.client.session

    def pasa_el_tiempo(self, **cuanto):
        """Los límites de un correo por minuto no son lo que se prueba aquí."""
        cache.clear()

    def enlace(self):
        return re.search(r"https?://\S+/cuenta/nueva/\S+", mail.outbox[-1].body)[0]


class Alta(Base):
    def test_de_principio_a_fin(self):
        self.assertRedirects(self.alta(), "/cuenta/verificar")
        self.assertFalse(self.dentro())
        self.assertEqual(mail.outbox[0].to, [CORREO])
        self.assertRedirects(self.verificar(), "/cuenta")
        self.assertTrue(self.dentro())
        usuario = User.objects.get()
        self.assertTrue(EmailAddress.objects.get().verified)
        self.assertNotIn("ana", usuario.username)  # nombre interno, al azar
        self.assertEqual((usuario.first_name, usuario.last_name, usuario.is_staff), ("", "", False))
        self.assertEqual(Aceptacion.objects.get().usuario, usuario)
        self.assertContains(self.client.get("/cuenta"), CORREO)

    def test_hay_que_aceptar_y_la_casilla_sale_sin_marcar(self):
        self.assertNotIn("checked", self.client.get("/cuenta/crear").content.decode().split("<main")[1].split("</main")[0])
        self.assertContains(self.alta(acepto=None), "Marca la casilla")
        self.assertFalse(User.objects.exists() or mail.outbox)

    def test_contrasena_floja_o_enorme(self):
        for clave in ("corta", "1234567890", "x" * 129):
            self.assertEqual(self.alta(clave=clave).status_code, 200)
        self.assertFalse(User.objects.exists())

    def test_codigo_mal_tres_veces(self):
        self.alta()
        bueno = self.codigo_enviado()
        malo = "000000" if bueno != "000000" else "111111"
        self.assertContains(self.verificar(malo), "no es correcto")
        self.verificar(malo)
        self.assertRedirects(self.verificar(malo), "/cuenta/entrar")
        self.verificar(bueno)
        self.assertFalse(self.dentro() or EmailAddress.objects.get().verified)

    def test_codigo_caducado(self):
        self.alta()
        with mock.patch("allauth.account.internal.flows.code_verification.time.time", return_value=(timezone.now() + timedelta(minutes=16)).timestamp()):
            self.assertRedirects(self.verificar(), "/cuenta/entrar")
        self.assertFalse(self.dentro())

    def test_el_codigo_solo_vale_en_el_navegador_que_lo_pidio(self):
        self.alta()
        otro = Client()
        otro.post("/cuenta/verificar", {"code": self.codigo_enviado()})
        self.assertNotIn("_auth_user_id", otro.session)

    def test_pedir_otro_codigo(self):
        self.alta()
        primero = self.codigo_enviado()
        self.client.post("/cuenta/verificar", {"action": "resend"})
        self.assertEqual(len(mail.outbox), 1)  # uno por minuto
        self.pasa_el_tiempo()
        self.client.post("/cuenta/verificar", {"action": "resend"})
        self.assertEqual(len(mail.outbox), 2)
        if primero != self.codigo_enviado():
            self.verificar(primero)
            self.assertFalse(self.dentro())
        self.verificar()
        self.assertTrue(self.dentro())

    def test_los_bots_que_rellenan_todo(self):
        self.assertEqual(self.alta(web="spam").status_code, 302)
        self.assertFalse(User.objects.exists() or mail.outbox)

    def test_altas_cerradas(self):
        with self.settings(CUENTAS_REGISTRO=False):
            self.assertContains(self.client.get("/cuenta/crear"), "no se pueden crear")
            self.alta()
        self.assertFalse(User.objects.exists())

    def test_cinco_por_hora_desde_la_misma_conexion(self):
        for n in range(5):
            self.alta(f"a{n}@ejemplo.com")
            self.client.cookies.clear()
        self.assertEqual(self.alta("a9@ejemplo.com").status_code, 429)

    def test_sin_verificar_no_se_entra(self):
        self.crear(verificado=False)
        self.assertRedirects(self.entrar(), "/cuenta/verificar")
        self.assertFalse(self.dentro())
        self.verificar()
        self.assertTrue(self.dentro())


class NadieSabeQuienTieneCuenta(Base):
    def paginas(self, correo):
        """Lo que ve quien se registra, paso a paso, sin lo que cambia siempre."""
        self.client.cookies.clear()
        vistas = [self.alta(correo)]
        for ruta in ("verificar", "crear", "entrar", "crear?empezar=1"):
            vistas.append(self.client.get(f"/cuenta/{ruta}"))
        self.client.cookies.clear()
        self.pasa_el_tiempo()
        self.alta(correo)
        vistas += [self.client.post("/cuenta/verificar", {"action": "resend"}), self.client.post("/cuenta/verificar", {"code": "abc"})]
        vistas += [self.client.post("/cuenta/verificar", {"code": "abc"}) for _ in range(2)]
        limpio = lambda r: re.sub(r'value="\w{64}"', "", r.content.decode()).replace(correo, "")
        return [(r.status_code, r.get("Location"), limpio(r)) for r in vistas]

    def test_registrarse_se_ve_igual_exista_o_no(self):
        self.crear()
        self.assertEqual(self.paginas(CORREO), self.paginas("nadie@ejemplo.com"))

    def test_si_existia_se_avisa_a_su_dueno(self):
        self.crear()
        self.alta(clave=NUEVA)
        self.assertEqual(User.objects.count(), 1)
        self.assertIn("Ya tenías una cuenta", mail.outbox[0].body)
        self.assertNotRegex(mail.outbox[0].body, r"\d{3} \d{3}")
        self.assertFalse(self.entrar(clave=NUEVA).status_code == 302)

    def test_entrar_mal_se_ve_igual(self):
        self.crear()
        limpio = lambda r: re.sub(r'value="[^"]*"', "", r.content.decode())
        uno, otro = self.entrar(clave="mala"), self.entrar("nadie@ejemplo.com", "mala")
        self.assertContains(uno, "no coinciden")
        self.assertEqual(limpio(uno), limpio(otro))

    def test_recuperar_responde_igual_y_no_molesta_a_desconocidos(self):
        self.crear()
        uno = self.client.post("/cuenta/recuperar", {"email": CORREO})
        otro = self.client.post("/cuenta/recuperar", {"email": "nadie@ejemplo.com"})
        self.assertEqual((uno.status_code, uno["Location"]), (otro.status_code, otro["Location"]))
        self.assertEqual([m.to for m in mail.outbox], [[CORREO]])

    def test_recuperar_tarda_lo_mismo(self):
        self.crear()
        with self.settings(CUENTAS_ESPERA=3), mock.patch("cuentas.formularios.sleep") as dormir:
            for correo in (CORREO, "nadie@ejemplo.com"):
                self.client.post("/cuenta/recuperar", {"email": correo})
        self.assertEqual(dormir.call_count, 2)
        for llamada in dormir.call_args_list:
            self.assertGreater(llamada.args[0], 1)

    def test_recuperar_con_el_correo_caido_o_agotado_tampoco_lo_dice(self):
        self.crear()
        correos = (CORREO, "nadie@ejemplo.com")
        with mock.patch("django.core.mail.EmailMultiAlternatives.send", side_effect=SMTPException):
            self.assertEqual({self.client.post("/cuenta/recuperar", {"email": c})["Location"] for c in correos}, {"/cuenta/recuperar/enviado"})
        with self.settings(CORREOS_AL_DIA=0):
            for correo in correos:
                self.assertContains(self.client.post("/cuenta/recuperar", {"email": correo}), "Prueba mañana")


class Entrar(Base):
    def test_dura_lo_que_el_navegador_salvo_que_se_pida(self):
        self.crear()
        self.entrar()
        self.assertTrue(self.client.session.get_expire_at_browser_close())
        self.assertEqual(self.client.cookies["sessionid"]["max-age"], "")
        self.client.post("/cuenta/salir")
        self.client.post("/cuenta/entrar", {"login": CORREO, "password": CLAVE, "remember": "on"})
        self.assertEqual(self.client.cookies["sessionid"]["max-age"], 14 * 24 * 60 * 60)
        self.assertTrue(self.client.cookies["sessionid"]["httponly"])
        self.assertEqual(self.client.cookies["sessionid"]["samesite"], "Lax")

    def test_tambien_al_crear_la_cuenta(self):
        for marcada, dias in (("on", 14), (None, 0)):
            self.client.cookies.clear()
            self.alta(f"a{dias}@ejemplo.com", remember=marcada)
            self.verificar()
            self.assertTrue(self.dentro())
            self.assertEqual(self.client.session.get_expire_at_browser_close(), not dias)

    def test_salir(self):
        self.crear()
        self.entrar()
        self.assertRedirects(self.client.post("/en/cuenta/salir"), "/en/", fetch_redirect_response=False)
        self.assertRedirects(self.client.get("/cuenta"), "/cuenta/entrar?next=/cuenta")

    def test_hace_falta_el_permiso_de_la_pagina(self):
        self.crear()
        cliente = Client(enforce_csrf_checks=True)
        for ruta, datos in (("entrar", {"login": CORREO, "password": CLAVE}), ("crear", {}), ("recuperar", {"email": CORREO}), ("salir", {})):
            self.assertEqual(cliente.post(f"/cuenta/{ruta}", datos).status_code, 403, ruta)
        self.assertEqual(mail.outbox, [])

    def test_cuenta_cerrada(self):
        self.crear(is_active=False)
        self.assertRedirects(self.entrar(), "/cuenta/cerrada")
        self.assertFalse(self.dentro())

    def test_lo_escrito_se_pinta_como_texto(self):
        malo = '"><script>alert(1)</script>'
        for ruta, campo in (("entrar", "login"), ("crear", "email"), ("recuperar", "email")):
            pagina = self.client.post(f"/cuenta/{ruta}?next={malo}", {campo: malo})
            self.assertNotContains(pagina, "<script>alert")


class Recuperar(Base):
    def pedir(self):
        self.client.post("/cuenta/recuperar", {"email": CORREO})
        return re.sub(r"https?://[^/]+", "", self.enlace())

    def test_de_principio_a_fin(self):
        usuario = self.crear()
        otro = Client()
        otro.post("/cuenta/entrar", {"login": CORREO, "password": CLAVE})
        ruta = self.pedir()
        formulario = self.client.get(ruta, follow=True)
        limpia = formulario.redirect_chain[-1][0]
        self.assertNotIn(ruta.split("-", 1)[1], limpia)  # la clave no se queda en la dirección
        self.assertContains(self.client.post(limpia, {"password1": "corta"}), "10")
        self.assertRedirects(self.client.post(limpia, {"password1": NUEVA}), "/cuenta")
        usuario.refresh_from_db()
        self.assertTrue(usuario.check_password(NUEVA))
        self.assertTrue(self.dentro())
        self.assertEqual(otro.get("/cuenta").status_code, 302)  # las demás sesiones se cierran
        self.assertIn("contraseña ha cambiado", mail.outbox[-1].body)
        self.assertContains(Client().get(ruta), "ya no sirve")  # un solo uso

    def test_caduca_en_una_hora(self):
        self.crear()
        ruta = self.pedir()
        with mock.patch("django.contrib.auth.tokens.PasswordResetTokenGenerator._now", return_value=(timezone.localtime() + timedelta(minutes=61)).replace(tzinfo=None)):
            self.assertContains(self.client.get(ruta), "ya no sirve")

    def test_el_enlace_no_se_fia_de_la_peticion(self):
        self.crear()
        with self.settings(ALLOWED_HOSTS=["*"], WEB="https://atlas.test"):
            self.client.post("/cuenta/recuperar", {"email": CORREO}, headers={"host": "mala.com"})
        self.assertTrue(self.enlace().startswith("https://atlas.test/cuenta/nueva/"))
        self.assertNotIn("mala.com", mail.outbox[-1].body + mail.outbox[-1].alternatives[0].content)

    def test_no_se_salta_los_dos_pasos(self):
        usuario = self.crear(is_staff=True, is_superuser=True)
        secreto = poner_dos_pasos(usuario)
        limpia = self.client.get(self.pedir(), follow=True).redirect_chain[-1][0]
        self.assertRedirects(self.client.post(limpia, {"password1": NUEVA}), "/cuenta/dos-pasos")
        self.assertFalse(self.dentro())
        self.client.post("/cuenta/dos-pasos", {"code": codigo(secreto)})
        self.assertTrue(self.dentro())

    def test_tres_por_hora(self):
        self.crear()
        for n in range(4):
            respuesta = self.client.post("/cuenta/recuperar", {"email": CORREO}, headers={"x-forwarded-for": f"81.0.0.{n}"})
        self.assertEqual(respuesta.status_code, 429)
        self.assertEqual(len(mail.outbox), 3)


class Correos(Base):
    def test_en_el_idioma_de_la_pagina(self):
        self.client.post("/en/cuenta/crear", {"email": CORREO, "password1": CLAVE, "acepto": "on"})
        mensaje = mail.outbox[0]
        self.assertIn("code", mensaje.subject)
        for texto in (mensaje.subject, mensaje.body, mensaje.alternatives[0].content):
            self.assertNotRegex(texto.replace("El Atlas del Maná", "").replace("Atlas del Maná", ""), r"[áéíóúñ¿¡]")

    def test_ni_ip_ni_nada_de_fuera(self):
        usuario = self.crear()
        ruta = self.client.post("/cuenta/recuperar", {"email": CORREO}, headers={"x-forwarded-for": "81.44.55.66"})
        limpia = self.client.get(re.sub(r"https?://[^/]+", "", self.enlace()), follow=True).redirect_chain[-1][0]
        self.client.post(limpia, {"password1": NUEVA}, headers={"x-forwarded-for": "81.44.55.66", "user-agent": "<b>x</b> Firefox/1 (Windows)"})
        self.assertEqual(len(mail.outbox), 2, ruta)
        self.assertIn("Firefox", mail.outbox[1].body)
        for mensaje in mail.outbox:
            todo = mensaje.body + mensaje.alternatives[0].content
            for malo in ("81.44.55.66", "<b>x", "<img", usuario.username):
                self.assertNotIn(malo, todo)

    def test_si_falla_se_dice_y_se_puede_repetir(self):
        with mock.patch("django.core.mail.EmailMultiAlternatives.send", side_effect=SMTPException("ana@ejemplo.com")):
            with self.assertLogs("cuentas", "ERROR") as registro:
                respuesta = self.alta()
        self.assertContains(respuesta, "No hemos podido enviar", status_code=503)
        self.assertNotIn("@", " ".join(registro.output))
        self.pasa_el_tiempo()
        self.assertRedirects(self.entrar(), "/cuenta/verificar")  # la cuenta no se ha perdido
        self.verificar()
        self.assertTrue(self.dentro())

    def test_al_llegar_al_tope_del_dia(self):
        with self.settings(CORREOS_AL_DIA=31, CORREOS_RESERVADOS=30):
            self.alta()
            self.client.cookies.clear()
            self.assertContains(self.alta("berta@ejemplo.com"), "mañana", status_code=503)
            self.assertEqual(CorreosDelDia.objects.get().cantidad, 1)
            self.crear("carla@ejemplo.com")
            self.client.post("/cuenta/recuperar", {"email": "carla@ejemplo.com"})
            self.assertEqual(mail.outbox[-1].to, ["carla@ejemplo.com"])  # para esto queda reserva


class EnLaWeb(Base):
    def test_el_acceso_cambia_al_entrar(self):
        self.assertContains(self.client.get("/glosario"), 'href="/cuenta/entrar"')
        self.crear()
        self.entrar()
        self.assertContains(self.client.get("/glosario"), 'href="/cuenta"')

    def test_cada_campo_dice_lo_que_falta(self):
        """Sin su aviso, `avisos.js` pediría el nombre de un comandante."""
        for ruta in ("entrar", "crear", "recuperar"):
            pagina = self.client.get(f"/cuenta/{ruta}").content.decode()
            for campo in re.findall(r"<input[^>]* required[^>]*>", pagina.split("<main")[1].split("</main")[0]):
                self.assertIn("data-falta", campo)

    def test_todas_en_los_dos_idiomas(self):
        for ruta in ("entrar", "crear", "recuperar", "recuperar/enviado", "cerrada", "nueva/1-mala"):
            for raiz, lang in (("", "es"), ("/en", "en")):
                pagina = self.client.get(f"{raiz}/cuenta/{ruta}")
                self.assertContains(pagina, f'<html lang="{lang}">')
                self.assertIn("no-store", pagina["Cache-Control"])
                self.assertEqual(pagina["Referrer-Policy"], "same-origin")
                self.assertNotContains(pagina, " style=")  # la política de contenido no los deja
                self.assertNotContains(pagina, " title=")
                if lang == "en":
                    visible = re.sub(r"<(script|svg).*?</\1>|<[^>]*>", " ", pagina.content.decode(), flags=re.S)
                    visible = visible.replace("El Atlas del Maná", "").replace("Raúl Guirao", "")
                    self.assertEqual(re.findall(r"\S*[áíóúñ¿¡«]\S*|\b(?:los|las|una|del|para|con|que|por|tus|sin)\b", visible, re.I), [], ruta)
