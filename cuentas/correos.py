"""Los correos que envía la web: qué dice cada uno y cómo se monta."""

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.formats import date_format

from comandantes.idioma import raiz, t, t_luego

from .navegador import leer

# Los que pide alguien que aún no ha entrado. Los demás son para recuperar o avisar, y tienen correos reservados.
NORMALES = ("account/email/email_confirmation_signup", "account/email/email_confirmation", "account/email/account_already_exists")
CONFIRMAR = "account/email/login_code"
AVISOS = {
    "account/email/password_reset": (t_luego("Has cambiado tu contraseña"), t_luego("Tu contraseña ha cambiado")),
    "account/email/password_changed": (t_luego("Has cambiado tu contraseña"), t_luego("Tu contraseña ha cambiado")),
    "account/email/password_set": (t_luego("Has puesto una contraseña"), t_luego("Tu cuenta ya tiene contraseña")),
    "socialaccount/email/account_connected": (t_luego("Has conectado Google a tu cuenta"), t_luego("Ya se puede entrar con Google en tu cuenta")),
    "socialaccount/email/account_disconnected": (t_luego("Has desconectado Google de tu cuenta"), t_luego("Ya no se puede entrar con Google en tu cuenta")),
    "account/email/email_changed": (t_luego("Has cambiado el correo de tu cuenta"), t_luego("El correo de tu cuenta ha cambiado")),
    "cuentas/borrada": (t_luego("Has borrado tu cuenta"), t_luego("Tu cuenta y sus datos se han borrado")),
    "mfa/email/totp_activated": (t_luego("Dos pasos activados"), t_luego("Ahora hacen falta dos pasos para entrar")),
    "mfa/email/recovery_codes_generated": (t_luego("Códigos de recuperación nuevos"), t_luego("Tienes códigos de recuperación nuevos")),
}

SIN_VUELTA = {
    "account/email/email_changed": t_luego("Si no has sido tú, escríbenos: en Privacidad está el contacto. Cambia también la contraseña de tu correo."),
    "cuentas/borrada": t_luego("No se puede recuperar. Si no has sido tú, cambia la contraseña de tu correo y escríbenos: en Privacidad está el contacto."),
}


def direccion(nombre, *args, **kwargs):
    return settings.WEB + reverse(nombre, args=args, kwargs=kwargs)


def _codigo(datos):
    numero = datos["code"]
    if datos["request"].user.is_authenticated:  # cambia el correo de su cuenta
        fin = t("¿No lo has pedido tú? No hagas nada: sin el código no cambia nada. Nunca te pediremos este código por correo ni por teléfono.")
    else:
        fin = t("¿No has creado una cuenta? No hagas nada: sin el código no se activa y se borra a los 7 días. Nunca te pediremos este código por correo ni por teléfono.")
    return {
        "asunto": t("Tu código para el Atlas del Maná"), "titulo": t("Confirma que este correo es tuyo"),
        "parrafos": [t("Escribe este código en la web:")], "codigo": f"{numero[:3]} {numero[3:]}",
        "despues": [t("Caduca en 15 minutos y sirve una sola vez.")],
        "fin": fin,
    }


def _confirmar(datos):
    numero = datos["code"]
    return {
        "asunto": t("Tu código para el Atlas del Maná"), "titulo": t("Confirma que eres tú"),
        "parrafos": [t("Escribe este código en la web:")], "codigo": f"{numero[:3]} {numero[3:]}",
        "despues": [t("Caduca en 15 minutos y sirve una sola vez.")],
        "fin": t("¿No lo has pedido tú? Alguien tiene tu sesión abierta: entra y cierra las demás en «Sesiones». Nunca te pediremos este código por correo ni por teléfono."),
    }


def _sin_uso(datos):
    """En los dos idiomas: no guardamos cuál usa cada persona."""
    def en(idioma):
        with translation.override(idioma):
            dia, entrar = date_format(datos["dia"], "j M Y"), direccion("account_login")
            return t("Borraremos tu cuenta del Atlas si no la usas"), entrar, [
                t("Llevas 24 meses sin usar tu cuenta del Atlas del Maná. Para no guardar datos de más, la borraremos a partir del {dia}, con sus favoritos.", dia=dia),
                t("Para conservarla, basta con entrar una vez antes de ese día. Si ya no la quieres, no hagas nada."),
            ]
    asunto, entrar, parrafos = en("es")
    asunto_en, entrar_en, parrafos_en = en("en")
    return {
        "asunto": f"{asunto} / {asunto_en}", "titulo": asunto, "parrafos": parrafos, "boton": ("Entrar / Sign in", entrar),
        "despues": [asunto_en, *parrafos_en, entrar_en], "fin": "",
    }


def _ya_tienes(datos):
    return {
        "asunto": t("Ya tienes cuenta en el Atlas del Maná"), "titulo": t("Ya tenías una cuenta"),
        "parrafos": [t("Alguien ha intentado crear una cuenta con este correo, y ya existe una.")],
        "boton": (t("Entrar"), direccion("account_login") + "?empezar=1"),
        "despues": [t("Si no recuerdas la contraseña, puedes cambiarla desde «He olvidado la contraseña».")],
        "fin": t("¿No has sido tú? No hagas nada. En la web no decimos si un correo tiene cuenta, para proteger tu privacidad."),
    }


def _recuperar(datos):
    return {
        "asunto": t("Cambia tu contraseña del Atlas del Maná"), "titulo": t("Pon una contraseña nueva"),
        "parrafos": [t("Has pedido cambiar la contraseña de tu cuenta.")],
        "boton": (t("Cambiar la contraseña"), datos["password_reset_url"]),
        "despues": [t("El enlace sirve una vez y caduca en una hora. Al cambiarla se cerrarán tus otras sesiones.")],
        "fin": t("¿No has sido tú? Ignora este correo: tu contraseña sigue igual."),
    }


def _aviso(plantilla, datos):
    asunto, titulo = AVISOS[plantilla]
    ahora, (navegador, sistema) = timezone.localtime(), leer(datos["request"])
    cuando = {"dia": date_format(ahora, "j M Y"), "hora": f"{ahora:%H:%M}"}
    if navegador and sistema:
        texto = t("Fue el {dia} a las {hora} (hora de España), desde {navegador} en {sistema}.", **cuando, navegador=navegador, sistema=sistema)
    else:
        texto = t("Fue el {dia} a las {hora} (hora de España).", **cuando)
    partes = {
        "asunto": str(asunto), "titulo": str(titulo), "parrafos": [texto, t("Si has sido tú, ya está todo.")],
        "boton": (t("No he sido yo"), direccion("account_reset_password")),
        "despues": [t("Si no has sido tú, cambia la contraseña cuanto antes: se cerrarán todas las sesiones.")], "fin": "",
    }
    # Con estos ya no se puede recuperar la cuenta desde aquí: hay que escribirnos.
    if plantilla in SIN_VUELTA:
        partes["boton"] = (t("No he sido yo"), f"{settings.WEB}{raiz()}/privacidad")
        partes["despues"] = [str(SIN_VUELTA[plantilla])]
    # Cambiar la contraseña no echaría a quien haya conectado su Google.
    if plantilla == "socialaccount/email/account_connected":
        partes["boton"] = (t("No he sido yo"), direccion("cuenta_acceso"))
        partes["despues"] = [t("Si no has sido tú, entra, desconecta Google en «Cómo entras» y cambia la contraseña cuanto antes.")]
    return partes


CORREOS = {NORMALES[0]: _codigo, NORMALES[1]: _codigo, NORMALES[2]: _ya_tienes, "account/email/password_reset_key": _recuperar, CONFIRMAR: _confirmar, "cuentas/sin_uso": _sin_uso}


def montar(plantilla, correo, datos):
    partes = _aviso(plantilla, datos) if plantilla in AVISOS else CORREOS[plantilla](datos)
    mensaje = EmailMultiAlternatives(
        partes["asunto"], render_to_string("cuentas/correo.txt", partes), settings.DEFAULT_FROM_EMAIL, [correo],
        headers={"Auto-Submitted": "auto-generated"},
    )
    mensaje.attach_alternative(render_to_string("cuentas/correo.html", partes), "text/html")
    return mensaje
