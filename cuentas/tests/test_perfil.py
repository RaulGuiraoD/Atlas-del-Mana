"""El perfil: apodo, avatar y aspecto."""

from unittest.mock import patch

from django.db import DatabaseError

from cuentas.models import Perfil

from .comun import ConCuentas

CORREO = "ana@ejemplo.com"


class ElPerfil(ConCuentas):
    def setUp(self):
        super().setUp()
        self.ana = self.crear(CORREO)
        self.entrar(CORREO)

    def guardar(self, apodo="Ana", avatar="luna", **mas):
        return self.client.post("/cuenta/perfil", {"apodo": apodo, "avatar": avatar, **mas})

    def test_es_lo_primero_de_la_cuenta(self):
        pagina = self.client.get("/cuenta").content.decode()
        self.assertIn('class="parte esta" id="perfil"', pagina)
        self.assertEqual(pagina.count('name="avatar"'), 13)  # doce y ninguno
        self.assertIn('class="parte esta" id="guardado"', self.client.get("/cuenta/tuyo").content.decode())

    def test_se_guarda_y_la_web_le_habla_con_el(self):
        self.assertContains(self.client.get("/"), "Compendio de Commander</p>")
        self.assertRedirects(self.guardar("  Ana   la Roja "), "/cuenta?listo=1#perfil", fetch_redirect_response=False)
        perfil = Perfil.objects.get()
        self.assertEqual((perfil.usuario, perfil.apodo, perfil.avatar), (self.ana, "Ana la Roja", "luna"))
        self.assertContains(self.client.get("/"), "Hola, Ana la Roja</p>")
        self.assertContains(self.client.get("/en/"), "Hi, Ana la Roja</p>")
        self.assertContains(self.client.get("/favoritos"), "#avatar-luna")
        self.assertContains(self.client.get("/partida"), 'data-apodo="Ana la Roja"')
        self.assertContains(self.client.get("/cuenta?listo=1"), "Guardado")

    def test_se_puede_quitar(self):
        self.guardar()
        self.guardar("", "")
        self.assertNotContains(self.client.get("/"), "Hola,")

    def test_se_pinta_como_texto_y_sin_trucos(self):
        self.guardar("<b>x</b>")
        for ruta in ("/", "/cuenta", "/partida", "/sugerencias?gracias=1"):
            self.assertNotContains(self.client.get(ruta), "<b>x</b>")
        # Ni saltos, ni letras invisibles que den la vuelta al texto.
        self.guardar("A\u202ena\n\u200b!")
        self.assertEqual(Perfil.objects.get().apodo, "Ana !")
        self.guardar("{0.__class__}")
        self.assertContains(self.client.get("/"), "Hola, {0.__class__}</p>")

    def test_lo_que_no_vale_no_cambia_nada(self):
        self.guardar()
        for apodo, avatar in (("x" * 21, "luna"), ("Ana", "otro")):
            self.assertEqual(self.guardar(apodo, avatar).status_code, 200)
            self.assertEqual(Perfil.objects.get().apodo, "Ana")

    def test_solo_el_suyo(self):
        self.guardar()
        otro = self.client_class()
        self.assertNotContains(otro.get("/"), "Ana")
        self.assertIn("/cuenta/entrar", otro.post("/cuenta/perfil", {"apodo": "x"})["Location"])

    def test_va_en_la_descarga_y_se_borra_con_la_cuenta(self):
        from cuentas.datos import todo
        self.guardar()
        self.assertEqual((todo(self.ana)["apodo"], todo(self.ana)["avatar"]), ("Ana", "luna"))
        self.ana.delete()
        self.assertFalse(Perfil.objects.exists())

    def test_sin_la_tabla_la_web_sigue(self):
        # La web se publica un momento antes de crear las tablas.
        with patch("cuentas.contexto.Perfil.objects.filter", side_effect=DatabaseError):
            self.assertEqual(self.client.get("/").status_code, 200)
