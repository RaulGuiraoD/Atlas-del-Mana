"""Entrar con Google: quién entra, quién se une y qué se guarda."""

import re
from unittest import mock
from urllib.parse import parse_qs, urlparse

import jwt
from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount, SocialToken
from django.contrib.auth.models import User
from django.core import mail
from django.test import Client, override_settings
from django.utils import timezone

from cuentas.models import Aceptacion, Preferencias

from .comun import CLAVE, ConCuentas, poner_dos_pasos

ID = "123-atlas.apps.googleusercontent.com"
CON_GOOGLE = {"google": {
    "APP": {"client_id": ID, "secret": "secreto"}, "SCOPE": ["openid", "email"],
    "AUTH_PARAMS": {"prompt": "select_account"}, "OAUTH_PKCE_ENABLED": True,
}}
CORREO = "ana@gmail.com"
NUEVA = "otra frase larga y distinta"


@override_settings(GOOGLE=True, SOCIALACCOUNT_PROVIDERS=CON_GOOGLE)
class Base(ConCuentas):
    def ir(self, cliente=None, **datos):
        return (cliente or self.client).post("/cuenta/google", datos)

    def volver(self, salida, cliente=None, raiz="", **dice):
        """Google responde; `dice` cambia lo que cuenta de la persona."""
        ahora = int(timezone.now().timestamp())
        ficha = {
            "iss": "https://accounts.google.com", "aud": ID, "sub": "1001", "email": CORREO, "email_verified": True,
            "iat": ahora, "exp": ahora + 3600, "name": "Ana Pérez", "given_name": "Ana", "picture": "https://lh3.googleusercontent.com/a", **dice,
        }
        estado = parse_qs(urlparse(salida["Location"]).query)["state"][0]
        with mock.patch("allauth.socialaccount.providers.oauth2.client.OAuth2Client.get_access_token") as pide:
            pide.return_value = {"access_token": "llave-de-google", "id_token": jwt.encode(ficha, "x" * 32, "HS256")}
            self.pedido = pide
            return (cliente or self.client).get(f"{raiz}/cuenta/google/vuelta", {"code": "abc", "state": estado})

    def google(self, cliente=None, datos=None, **dice):
        return self.volver(self.ir(cliente, **(datos or {})), cliente, **dice)

    def alta(self, **dice):
        self.google(**dice)
        return self.client.post("/cuenta/google/crear", {"acepto": "on"})

    def dentro(self, cliente=None):
        return (cliente or self.client).get("/cuenta").status_code == 200

    def codigo_enviado(self):
        return re.search(r"^\s*(\d{3}) (\d{3})\s*$", mail.outbox[-1].body, re.M).expand(r"\1\2")

    def confirmar(self):
        """Quien no tiene contraseña, con un código."""
        self.client.post("/cuenta/confirmar/codigo", {})
        return self.client.post("/cuenta/confirmar/codigo/escribir", {"code": self.codigo_enviado()})


class Apagado(ConCuentas):
    def test_sin_claves_no_existe(self):
        for ruta in ("google", "google/vuelta", "google/crear"):
            self.assertEqual(self.client.get(f"/cuenta/{ruta}").status_code, 404)
            self.assertEqual(self.client.post(f"/cuenta/{ruta}").status_code, 404)
        for ruta in ("entrar", "crear"):
            pagina = self.client.get(f"/cuenta/{ruta}")
            self.assertNotContains(pagina, "Google")
            self.assertNotIn("google", pagina["Content-Security-Policy"])


class Ida(Base):
    def test_lo_que_se_le_pide(self):
        salida = self.ir()
        destino = urlparse(salida["Location"])
        datos = {k: v[0] for k, v in parse_qs(destino.query).items()}
        self.assertEqual((destino.scheme, destino.netloc), ("https", "accounts.google.com"))
        self.assertEqual(set(datos["scope"].split()), {"openid", "email"})  # ni nombre ni foto
        self.assertEqual(datos["code_challenge_method"], "S256")
        self.assertEqual(datos["redirect_uri"], "http://localhost:8000/cuenta/google/vuelta")

    @override_settings(ALLOWED_HOSTS=["*"])
    def test_la_vuelta_no_la_decide_la_peticion(self):
        salida = self.client.post("/cuenta/google", headers={"host": "malo.com"})
        self.assertNotIn("malo.com", salida["Location"])

    def test_nadie_cambia_lo_que_se_pide_desde_la_direccion(self):
        salida = self.client.post("/cuenta/google?scope=https://mail.google.com/&auth_params=redirect_uri%3Dhttps://malo.com&process=connect")
        self.assertNotIn("mail.google", salida["Location"])
        self.assertNotIn("malo.com", salida["Location"])

    def test_solo_con_el_boton_y_su_permiso(self):
        self.assertEqual(self.client.get("/cuenta/google").status_code, 405)
        self.assertEqual(self.ir(Client(enforce_csrf_checks=True)).status_code, 403)

    def test_la_politica_solo_se_abre_donde_esta_el_boton(self):
        for ruta in ("/cuenta/entrar", "/cuenta/crear"):
            pagina = self.client.get(ruta)
            self.assertContains(pagina, "Continuar con Google")
            self.assertIn("form-action 'self' https://accounts.google.com;", pagina["Content-Security-Policy"] + ";")
        for ruta in ("/", "/cuenta/recuperar"):
            self.assertNotIn("google", self.client.get(ruta)["Content-Security-Policy"])

    def test_con_tope(self):
        self.assertEqual([self.ir().status_code for _ in range(21)][-1], 429)


class Nueva(Base):
    def test_hay_que_aceptar_antes_de_crearla(self):
        self.assertRedirects(self.google(), "/cuenta/google/crear")
        self.assertFalse(User.objects.exists())
        self.assertContains(self.client.get("/cuenta/google/crear"), CORREO)
        self.assertContains(self.client.post("/cuenta/google/crear"), "Marca la casilla")
        self.assertFalse(User.objects.exists() or self.dentro())
        self.assertRedirects(self.client.post("/cuenta/google/crear", {"acepto": "on"}), "/cuenta")
        self.assertTrue(self.dentro())
        self.assertEqual(Aceptacion.objects.get().usuario, User.objects.get())
        self.assertFalse(mail.outbox)  # Google ya ha comprobado el correo

    def test_solo_se_guarda_el_numero_y_el_correo(self):
        self.alta()
        usuario, cuenta = User.objects.get(), SocialAccount.objects.get()
        self.assertEqual((cuenta.uid, cuenta.extra_data), ("1001", {"email": CORREO}))
        self.assertEqual((usuario.email, usuario.first_name, usuario.last_name), (CORREO, "", ""))
        self.assertNotIn("ana", usuario.username)
        self.assertFalse(SocialToken.objects.exists() or usuario.has_usable_password())
        self.assertNotIn("Ana P", str(dict(self.client.session)))

    def test_el_correo_no_se_puede_cambiar_por_otro(self):
        self.google()
        self.client.post("/cuenta/google/crear", {"acepto": "on", "email": "jefe@gmail.com"})
        self.assertEqual(User.objects.get().email, CORREO)

    def test_un_correo_que_no_es_de_google_pide_codigo(self):
        """Google lo comprobó un día, pero puede haber cambiado de dueño."""
        for dice in ({"email": "ana@ejemplo.com"}, {"email": "ana@ejemplo.org", "email_verified": False, "sub": "7", "hd": "ejemplo.org"}):
            with self.subTest(dice):
                self.client.logout()
                self.assertRedirects(self.alta(**dice), "/cuenta/verificar")
                self.assertFalse(self.dentro())
                self.assertRedirects(self.client.post("/cuenta/verificar", {"code": self.codigo_enviado()}), "/cuenta")

    def test_un_correo_de_empresa_en_google_vale(self):
        self.assertRedirects(self.alta(email="ana@empresa.com", hd="empresa.com"), "/cuenta")

    def test_vuelve_a_entrar_aunque_cambie_su_correo_en_google(self):
        self.alta()
        self.client.logout()
        self.assertRedirects(self.google(email="otra@gmail.com"), "/cuenta")
        self.assertEqual(User.objects.get().email, CORREO)

    def test_mantener_la_sesion_solo_si_se_pide(self):
        self.google()
        self.client.post("/cuenta/google/crear", {"acepto": "on"})
        self.assertTrue(self.client.session.get_expire_at_browser_close())
        self.client.logout()
        self.google(datos={"remember": "on"})
        self.assertFalse(self.client.session.get_expire_at_browser_close())

    @override_settings(CUENTAS_REGISTRO=False)
    def test_con_las_altas_cerradas(self):
        self.google()
        self.client.post("/cuenta/google/crear", {"acepto": "on"})
        self.assertFalse(User.objects.exists())

    def test_en_ingles(self):
        salida = self.client.post("/en/cuenta/google")
        self.assertIn("%2Fen%2Fcuenta%2Fgoogle%2Fvuelta", salida["Location"])
        self.assertRedirects(self.volver(salida, raiz="/en"), "/en/cuenta/google/crear")
        self.assertContains(self.client.get("/en/cuenta/google/crear"), "Create account")


class YaExiste(Base):
    def test_se_une_si_el_correo_esta_comprobado_en_los_dos(self):
        usuario = self.crear(CORREO)
        self.assertRedirects(self.google(), "/cuenta")
        self.assertEqual(SocialAccount.objects.get().user, usuario)
        self.assertTrue(User.objects.get().check_password(CLAVE))
        self.assertEqual((mail.outbox[-1].to, mail.outbox[-1].subject), ([CORREO], "Has conectado Google a tu cuenta"))
        self.assertIn("/cuenta/acceso", mail.outbox[-1].body)

    def test_no_se_une_con_un_correo_que_no_es_de_google(self):
        self.crear("ana@ejemplo.com")
        self.assertRedirects(self.alta(email="ana@ejemplo.com"), "/cuenta/verificar")
        self.assertFalse(SocialAccount.objects.exists() or self.dentro())
        self.assertIn("Ya tienes cuenta", mail.outbox[-1].subject)  # solo lo sabe su dueño

    def test_una_cuenta_sin_verificar_no_estorba_ni_se_hereda(self):
        """Alguien pudo crearla con un correo ajeno: su contraseña no puede servir después."""
        self.crear(CORREO, verificado=False)
        self.assertRedirects(self.alta(), "/cuenta")
        usuario = User.objects.get()
        self.assertFalse(usuario.has_usable_password())
        self.assertTrue(EmailAddress.objects.get().verified)

    def test_la_de_administracion_sigue_pidiendo_los_dos_pasos(self):
        usuario = self.crear(CORREO, is_staff=True, is_superuser=True)
        poner_dos_pasos(usuario)
        self.assertRedirects(self.google(), "/cuenta/dos-pasos")
        self.assertFalse(self.dentro())

    def test_nunca_se_borra_la_de_administracion(self):
        self.crear(CORREO, verificado=False, is_staff=True)
        self.alta()
        self.assertTrue(User.objects.get().is_staff)
        self.assertFalse(self.dentro())


class Fallos(Base):
    def test_si_se_cancela_se_vuelve_a_entrar(self):
        estado = parse_qs(urlparse(self.ir()["Location"]).query)["state"][0]
        vuelta = self.client.get("/cuenta/google/vuelta", {"error": "access_denied", "state": estado}, follow=True)
        self.assertEqual(vuelta.request["PATH_INFO"], "/cuenta/entrar")
        self.assertNotContains(vuelta, 'class="aviso"')

    def test_una_vuelta_que_no_se_ha_pedido(self):
        for datos in ({}, {"code": "abc"}, {"code": "abc", "state": "inventado"}):
            self.assertContains(self.client.get("/cuenta/google/vuelta", datos, follow=True), "No hemos podido entrar con Google")

    def test_la_vuelta_no_sirve_en_otro_navegador_ni_dos_veces(self):
        salida = self.ir()
        self.assertRedirects(self.volver(salida, Client()), "/cuenta/entrar")
        self.assertRedirects(self.volver(salida), "/cuenta/google/crear")
        self.assertRedirects(self.volver(salida), "/cuenta/entrar")

    def test_una_ficha_que_no_es_para_nosotros(self):
        for dice in ({"aud": "otra-web"}, {"iss": "https://malo.com"}, {"exp": 1}, {"email": ""}, {"sub": ""}):
            with self.subTest(dice):
                self.assertRedirects(self.google(**dice), "/cuenta/entrar")
        self.assertFalse(User.objects.exists())


class MiCuenta(Base):
    def setUp(self):
        super().setUp()
        self.usuario = self.crear()
        self.entrar()

    def confirmar(self):
        return self.client.post("/cuenta/confirmar", {"password": CLAVE})

    def test_conectar_pide_confirmar_quien_eres(self):
        self.assertIn("/cuenta/confirmar?next=", self.ir()["Location"])
        self.confirmar()
        self.assertContains(self.client.get("/cuenta/acceso?confirmado=1"), "Ya puedes conectar Google")
        self.assertRedirects(self.google(), "/cuenta/acceso#acceso", fetch_redirect_response=False)
        self.assertEqual(SocialAccount.objects.get().user, self.usuario)
        self.assertContains(self.client.get("/cuenta/acceso"), CORREO)
        self.assertEqual(mail.outbox[-1].to, ["ana@ejemplo.com"])
        otro = Client()
        self.google(otro)
        self.assertTrue(self.dentro(otro))

    def test_un_google_no_puede_estar_en_dos_cuentas(self):
        SocialAccount.objects.create(user=self.crear("berta@ejemplo.com"), provider="google", uid="1001")
        self.confirmar()
        self.google()
        self.assertContains(self.client.get("/cuenta/acceso"), "ya se usa en otra cuenta")
        self.assertEqual(SocialAccount.objects.get().user.email, "berta@ejemplo.com")

    def test_desconectar(self):
        SocialAccount.objects.create(user=self.usuario, provider="google", uid="1001", extra_data={"email": CORREO})
        self.assertIn("/cuenta/confirmar", self.client.post("/cuenta/google/quitar")["Location"])
        self.confirmar()
        self.client.post("/cuenta/google/quitar")
        self.assertFalse(SocialAccount.objects.exists())
        self.assertEqual(mail.outbox[-1].subject, "Has desconectado Google de tu cuenta")

    def test_solo_se_quita_el_propio(self):
        SocialAccount.objects.create(user=self.crear("berta@ejemplo.com"), provider="google", uid="1001")
        self.confirmar()
        self.client.post("/cuenta/google/quitar")
        self.assertTrue(SocialAccount.objects.exists())


class SinContrasena(Base):
    def setUp(self):
        super().setUp()
        self.alta()

    def test_no_se_queda_sin_forma_de_entrar(self):
        pagina = self.client.get("/cuenta/acceso")
        self.assertContains(pagina, "pon antes una contraseña")
        self.assertNotContains(pagina, "/cuenta/google/quitar")
        self.confirmar()
        self.client.post("/cuenta/google/quitar")
        self.assertTrue(SocialAccount.objects.exists())

    def test_confirma_con_un_codigo(self):
        self.assertRedirects(self.client.get("/cuenta/confirmar?next=/cuenta/datos"), "/cuenta/confirmar/codigo?next=%2Fcuenta%2Fdatos")
        self.client.post("/cuenta/confirmar/codigo", {"next": "/cuenta/datos"})
        self.assertEqual(mail.outbox[-1].to, [CORREO])
        self.assertIn("eres tú", mail.outbox[-1].body)
        numero = self.codigo_enviado()
        malo = "000000" if numero != "000000" else "111111"
        self.assertContains(self.client.post("/cuenta/confirmar/codigo/escribir", {"code": malo}), "no es correcto")
        self.assertRedirects(self.client.post("/cuenta/confirmar/codigo/escribir", {"code": numero, "next": "/cuenta/datos"}), "/cuenta/datos")
        self.assertEqual(self.client.post("/cuenta/descargar").status_code, 200)

    def test_quien_tiene_contrasena_confirma_con_ella(self):
        otro = Client()
        self.crear("berta@ejemplo.com")
        otro.post("/cuenta/entrar", {"login": "berta@ejemplo.com", "password": CLAVE})
        self.assertRedirects(otro.get("/cuenta/confirmar/codigo"), "/cuenta/confirmar")

    def test_poner_contrasena(self):
        self.assertRedirects(self.client.get("/cuenta/contrasena"), "/cuenta/contrasena/poner", fetch_redirect_response=False)
        self.assertIn("/cuenta/confirmar/codigo", self.client.get("/cuenta/contrasena/poner")["Location"])
        self.confirmar()
        self.assertContains(self.client.post("/cuenta/contrasena/poner", {"password1": "corta"}), "password1")
        self.assertRedirects(self.client.post("/cuenta/contrasena/poner", {"password1": NUEVA}), "/cuenta/acceso#acceso", fetch_redirect_response=False)
        self.assertTrue(User.objects.get().check_password(NUEVA))
        self.assertEqual(Preferencias.objects.get().contrasena_cambiada, timezone.localdate())
        self.assertEqual(mail.outbox[-1].subject, "Has puesto una contraseña")
        self.assertContains(self.client.get("/cuenta/acceso"), "/cuenta/google/quitar")

    def test_descargar_cuenta_lo_de_google(self):
        self.confirmar()
        datos = self.client.post("/cuenta/descargar").json()
        self.assertEqual((datos["google"][0]["numero"], datos["google"][0]["correo"]), ("1001", CORREO))

    def test_borrar(self):
        self.assertIn("/cuenta/confirmar", self.client.post("/cuenta/borrar")["Location"])
        self.assertTrue(User.objects.exists())
        self.confirmar()
        self.assertNotContains(self.client.get("/cuenta/borrar"), 'type="password"')
        self.assertRedirects(self.client.post("/cuenta/borrar"), "/cuenta/borrada")
        self.assertFalse(User.objects.exists() or SocialAccount.objects.exists())
