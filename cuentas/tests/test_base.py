"""La base de las cuentas: tablas, contraseñas, límites y qué pasa cuando están apagadas."""

from datetime import timedelta
from io import StringIO

from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.core.cache import cache, caches
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone

from comandantes import importacion
from comandantes.models import Carta
from comandantes.tests.cartas import carta
from cuentas import limites
from cuentas.adaptador import Adaptador
from cuentas.models import ArteElegido, Contador, CorreosDelDia, Favorito, Preferencias, Sesion

from .comun import CLAVE, ConCuentas

RUTAS = ("entrar", "salir", "confirmar", "dos-pasos", "dos-pasos/activar", "dos-pasos/confirmar", "dos-pasos/codigos", "dos-pasos/codigos/nuevos")


class Apagadas(TestCase):
    @override_settings(CUENTAS=False)
    def test_ni_paginas_ni_consultas(self):
        for ruta in RUTAS:
            for raiz in ("", "/en"):
                with self.subTest(ruta), self.assertNumQueries(0):
                    self.assertEqual(self.client.get(f"{raiz}/cuenta/{ruta}").status_code, 404)

    @override_settings(CUENTAS=False)
    def test_el_admin_entra_como_siempre(self):
        User.objects.create_superuser("raul", "raul@ejemplo.com", CLAVE)
        self.assertContains(self.client.get("/admin/login/"), 'name="username"')
        self.client.post("/admin/login/", {"username": "raul", "password": CLAVE})
        self.assertEqual(self.client.get("/admin/").status_code, 200)

    def test_la_web_no_enlaza_nada_todavia(self):
        self.assertNotContains(self.client.get("/"), "/cuenta")


class Contrasenas(TestCase):
    def test_argon2(self):
        self.assertTrue(User.objects.create_user("a", password=CLAVE).password.startswith("argon2$argon2id$"))

    def test_las_de_antes_se_pasan_al_entrar(self):
        usuario = User(username="raul")
        usuario.password = make_password(CLAVE, hasher="pbkdf2_sha256")
        usuario.save()
        self.assertTrue(usuario.check_password(CLAVE))
        usuario.refresh_from_db()
        self.assertTrue(usuario.password.startswith("argon2$"))

    def test_cortas_comunes_numeros_o_como_el_correo(self):
        usuario = User(email="ana.garcia@ejemplo.com")
        for mala in ("corta", "9 letras.", "1234567890", "password123", "8472910563", "ana.garcia1"):
            with self.subTest(mala), self.assertRaises(ValidationError):
                validate_password(mala, usuario)
        validate_password(CLAVE, usuario)


class Limites(ConCuentas):
    def test_la_cache_es_comun_y_la_de_la_web_sigue_en_memoria(self):
        self.assertIn("DatabaseCache", settings.CACHES["default"]["BACKEND"])
        self.assertGreaterEqual(settings.CACHES["default"]["OPTIONS"]["MAX_ENTRIES"], 10000)
        self.assertIn("LocMemCache", settings.CACHES["memoria"]["BACKEND"])
        cache.set("a", 1)
        self.assertEqual(Contador.objects.count(), 1)

    def test_la_web_de_siempre_no_toca_la_cache_comun(self):
        importacion.importar_cartas([carta("Ana")])
        for ruta in ("/", "/comandante/ana", "/api/filtros", "/glosario"):
            self.client.get(ruta)
        self.assertEqual(Contador.objects.count(), 0)

    def test_cinco_fallos_por_correo_aunque_cambie_la_conexion(self):
        self.crear()
        for n in range(5):
            self.entrar(clave="mala", ip=f"81.0.0.{n}")
        self.assertNotIn("_auth_user_id", self.client.session)
        self.entrar(ip="81.0.0.99")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_diez_fallos_por_conexion_aunque_cambie_el_correo(self):
        self.crear()
        for n in range(10):
            self.entrar(f"otra{n}@ejemplo.com", "mala")
        self.entrar()
        self.assertNotIn("_auth_user_id", self.client.session)
        self.entrar(ip="82.0.0.1")
        self.assertIn("_auth_user_id", self.client.session)

    def test_la_ip_no_se_guarda(self):
        self.entrar(clave="mala", ip="81.44.55.66")
        claves = " ".join(Contador.objects.values_list("cache_key", flat=True))
        self.assertIn("login_failed", claves)
        self.assertNotIn("81.44.55.66", claves)
        self.assertNotIn("ana@", claves)

    def test_una_casa_con_ipv6_es_una_sola(self):
        def ident(ip):
            return Adaptador().get_client_ip(RequestFactory().get("/", headers={"x-forwarded-for": ip}))
        self.assertEqual(ident("2a02:1:2:3::1"), ident("2a02:1:2:3:ffff::9"))
        self.assertNotEqual(ident("2a02:1:2:3::1"), ident("2a02:1:2:4::1"))
        self.assertEqual(ident("81.0.0.1, 10.0.0.1"), ident("81.0.0.1"))

    def test_correos_al_dia_con_reserva(self):
        with self.settings(CORREOS_AL_DIA=5, CORREOS_RESERVADOS=2):
            self.assertEqual([limites.cabe_correo(f"{n}@a.com") for n in range(4)], [True, True, True, False])
            self.assertEqual([limites.cabe_correo(f"{n}@a.com", reserva=True) for n in range(3)], [True, True, False])
        self.assertEqual(CorreosDelDia.objects.get().cantidad, 5)

    def test_correos_por_persona(self):
        self.assertEqual([limites.cabe_correo(c) for c in ("a@a.com", "A@a.com ", "a@a.com", "a@a.com", "a@a.com", "a@a.com")], [True] * 5 + [False])
        self.assertTrue(limites.cabe_correo("b@a.com"))
        self.assertEqual(CorreosDelDia.objects.get().cantidad, 6)  # lo que no sale no cuenta

    def test_cerrar_las_altas(self):
        for abierto in (True, False):
            with self.settings(CUENTAS_REGISTRO=abierto):
                self.assertIs(Adaptador().is_open_for_signup(None), abierto)


class Tablas(ConCuentas):
    def setUp(self):
        super().setUp()
        importacion.importar_cartas([carta("Ana"), carta("Berta")])
        self.ana, self.berta = Carta.objects.order_by("nombre_en")
        self.usuario = self.crear()

    def test_un_favorito_no_se_repite(self):
        Favorito.objects.create(usuario=self.usuario, carta=self.ana)
        Favorito.objects.create(usuario=self.usuario, carta=self.ana, segunda=self.berta)
        for segunda in (None, self.berta):
            with self.assertRaises(IntegrityError), transaction.atomic():
                Favorito.objects.create(usuario=self.usuario, carta=self.ana, segunda=segunda)

    def test_borrar_la_cuenta_no_deja_nada(self):
        Favorito.objects.create(usuario=self.usuario, carta=self.ana)
        ArteElegido.objects.create(usuario=self.usuario, carta=self.ana, arte="x")
        Preferencias.objects.create(usuario=self.usuario, grimorio="abisal")
        Sesion.objects.create(usuario=self.usuario, clave="s", navegador="Firefox en Linux")
        self.usuario.delete()
        for modelo in (Favorito, ArteElegido, Preferencias, Sesion, EmailAddress):
            self.assertFalse(modelo.objects.exists(), modelo)
        self.assertEqual(Carta.objects.count(), 2)

    def test_ninguna_tabla_nuestra_guarda_la_ip(self):
        for modelo in (Favorito, ArteElegido, Preferencias, Sesion):
            self.assertFalse({"ip", "direccion"} & {c.name for c in modelo._meta.fields})


class Limpiar(ConCuentas):
    def limpiar(self):
        salida = StringIO()
        call_command("limpiar_cuentas", stdout=salida)
        return salida.getvalue()

    def test_solo_las_que_no_se_verificaron_en_una_semana(self):
        vieja = timezone.now() - timedelta(days=8)
        for correo, verificado, campos in (
            ("vieja@a.com", False, {"date_joined": vieja}), ("nueva@a.com", False, {}),
            ("buena@a.com", True, {"date_joined": vieja}), ("jefa@a.com", False, {"date_joined": vieja, "is_staff": True}),
        ):
            self.crear(correo, verificado, **campos)
        User.objects.create_superuser("raul", password=CLAVE, date_joined=vieja)  # sin correo
        salida = self.limpiar()
        self.assertEqual(set(User.objects.values_list("email", flat=True)), {"nueva@a.com", "buena@a.com", "jefa@a.com", ""})
        self.assertNotIn("@", salida)  # los registros de GitHub son públicos

    def test_sesiones_y_contadores_caducados(self):
        ayer = timezone.now() - timedelta(days=1)
        Session.objects.create(session_key="vieja", session_data="", expire_date=ayer)
        Session.objects.create(session_key="viva", session_data="", expire_date=timezone.now() + timedelta(days=1))
        usuario = self.crear()
        Sesion.objects.create(usuario=usuario, clave="vieja")
        Sesion.objects.create(usuario=usuario, clave="viva")
        cache.set("queda", 1, 600)
        Contador.objects.create(cache_key="fuera", value="", expires=ayer)
        CorreosDelDia.objects.create(dia=ayer.date() - timedelta(days=1), cantidad=3)
        self.limpiar()
        self.assertEqual(Session.objects.get().session_key, "viva")
        self.assertEqual(Sesion.objects.get().clave, "viva")
        self.assertEqual(Contador.objects.count(), 1)
        self.assertFalse(CorreosDelDia.objects.exists())
