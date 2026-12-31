"""/admin pide siempre los dos pasos cuando hay cuentas."""

from io import StringIO

from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from django.contrib.auth.models import User
from django.core.management import call_command

from .comun import CLAVE, ConCuentas, codigo, poner_dos_pasos


class Administracion(ConCuentas):
    def confirmar(self):
        return self.client.post("/cuenta/confirmar", {"password": CLAVE, "next": "/cuenta/dos-pasos/activar"}, follow=True)

    def test_sin_entrar_lleva_a_la_cuenta(self):
        for ruta in ("/admin/", "/admin/login/?next=/admin/"):
            respuesta = self.client.get(ruta, follow=True)
            self.assertEqual(respuesta.redirect_chain[-1][0], "/cuenta/entrar?next=%2Fadmin%2F")

    def test_el_formulario_antiguo_ya_no_sirve(self):
        self.admin()
        self.client.post("/admin/login/", {"username": "raul-ejemplo.com", "password": CLAVE})
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_sin_dos_pasos_hay_que_ponerlos(self):
        self.admin()
        self.entrar("raul@ejemplo.com")
        respuesta = self.client.get("/admin/", follow=True)
        # Aunque se acabe de entrar, lo delicado vuelve a pedir la contraseña.
        self.assertIn("/cuenta/dos-pasos/activar", [r[0] for r in respuesta.redirect_chain])
        self.assertTrue(respuesta.redirect_chain[-1][0].startswith("/cuenta/confirmar"))
        self.assertContains(self.confirmar(), '<svg width=')
        self.assertEqual(self.client.get("/admin/comandantes/carta/").status_code, 302)

    def test_activarlos_de_principio_a_fin(self):
        self.admin()
        self.entrar("raul@ejemplo.com")
        self.client.get("/cuenta/dos-pasos/activar")
        pagina = self.confirmar()
        secreto = pagina.context["form"].secret
        self.assertContains(pagina, secreto)
        self.assertContains(self.client.post("/cuenta/dos-pasos/activar", {"code": "000000"}), "incorrecto")
        respuesta = self.client.post("/cuenta/dos-pasos/activar", {"code": codigo(secreto, 0)}, follow=True)
        self.assertEqual(respuesta.redirect_chain[-1][0], "/cuenta/dos-pasos/codigos")
        self.assertEqual(len(respuesta.context["unused_codes"]), 10)
        respuesta = self.client.get("/admin/", follow=True)
        self.assertEqual(respuesta.redirect_chain[-1][0], "/cuenta/dos-pasos/confirmar?next=%2Fadmin%2F")
        respuesta = self.client.post("/cuenta/dos-pasos/confirmar", {"code": codigo(secreto), "next": "/admin/"}, follow=True)
        self.assertEqual(respuesta.redirect_chain[-1][0], "/admin/")
        self.assertEqual(respuesta.status_code, 200)

    def test_con_dos_pasos_la_contrasena_no_basta(self):
        secreto = poner_dos_pasos(self.admin())
        respuesta = self.entrar("raul@ejemplo.com", siguiente="/admin/")
        self.assertRedirects(respuesta, "/cuenta/dos-pasos", fetch_redirect_response=False)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.client.post("/cuenta/dos-pasos", {"code": "000000"})
        self.assertNotIn("_auth_user_id", self.client.session)
        respuesta = self.client.post("/cuenta/dos-pasos", {"code": codigo(secreto)}, follow=True)
        self.assertEqual(respuesta.redirect_chain[-1][0], "/admin/")
        self.assertEqual(self.client.get("/admin/").status_code, 200)

    def test_un_codigo_de_recuperacion_tambien_entra_y_solo_una_vez(self):
        from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes
        usuario = self.admin()
        poner_dos_pasos(usuario)
        uno = RecoveryCodes.activate(usuario).get_unused_codes()[0]
        self.entrar("raul@ejemplo.com")
        self.client.post("/cuenta/dos-pasos", {"code": uno})
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        self.client.logout()
        self.entrar("raul@ejemplo.com")
        self.client.post("/cuenta/dos-pasos", {"code": uno})
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_una_sesion_anterior_a_los_dos_pasos_no_vale(self):
        usuario = self.admin()
        poner_dos_pasos(usuario)
        self.client.force_login(usuario)
        self.assertEqual(self.client.get("/admin/comandantes/carta/").status_code, 302)

    def test_quien_no_administra_no_pasa_ni_ve_los_dos_pasos(self):
        self.crear()
        self.entrar()
        self.assertEqual(self.client.get("/admin/", follow=True).status_code, 403)
        for ruta in ("activar", "confirmar", "codigos", "codigos/nuevos"):
            self.assertEqual(self.client.get(f"/cuenta/dos-pasos/{ruta}").status_code, 404, ruta)

    def test_no_se_puede_salir_a_otra_web(self):
        self.admin()
        respuesta = self.entrar("raul@ejemplo.com", siguiente="https://mala.com/")
        self.assertNotIn("mala.com", respuesta["Location"])
        self.assertNotIn("mala.com", self.client.get("/admin/login/?next=https://mala.com/")["Location"])

    def test_la_clave_de_los_dos_pasos_va_cifrada(self):
        secreto = poner_dos_pasos(self.admin())
        self.assertNotIn(secreto, str(Authenticator.objects.get().data))

    def test_en_el_admin_no_se_ven_ni_codigos_ni_guardado(self):
        from django.contrib import admin
        visibles = {m.__name__ for m in admin.site._registry}
        self.assertFalse(visibles & {"Authenticator", "Favorito", "ArteElegido", "Sesion", "Contador"})

    def test_paginas_sin_guardar_ni_indexar(self):
        pagina = self.client.get("/cuenta/entrar")
        self.assertIn("no-store", pagina["Cache-Control"])
        self.assertContains(pagina, '<meta name="robots" content="noindex">')
        self.assertContains(pagina, "comandantes/permisos.js")

    def test_salir_solo_con_boton(self):
        self.crear()
        self.entrar()
        self.client.get("/cuenta/salir")
        self.assertIn("_auth_user_id", self.client.session)
        self.client.post("/cuenta/salir")
        self.assertNotIn("_auth_user_id", self.client.session)


class PrepararAdmin(ConCuentas):
    def orden(self, *args):
        salida = StringIO()
        call_command("preparar_admin", *args, stdout=salida)
        return salida.getvalue()

    def test_da_por_bueno_el_correo_de_quien_administra(self):
        User.objects.create_superuser("raul", "Raul@ejemplo.com", CLAVE)
        User.objects.create_user("ana", "ana@ejemplo.com", CLAVE)
        for _ in range(2):
            salida = self.orden()
        correo = EmailAddress.objects.get()
        self.assertTrue(correo.verified and correo.primary)
        self.assertNotIn("@", salida)
        self.entrar("raul@ejemplo.com")
        self.assertIn("_auth_user_id", self.client.session)

    def test_avisa_si_no_tiene_correo(self):
        User.objects.create_superuser("raul", password=CLAVE)
        self.assertIn("sin correo", self.orden())

    def test_quitar_los_dos_pasos_si_se_pierde_el_movil(self):
        poner_dos_pasos(self.admin())
        self.orden("--sin-dos-pasos", "raul-ejemplo.com")
        self.assertFalse(Authenticator.objects.exists())
