"""Los formularios de las cuentas: los de allauth, con nuestros textos."""

from time import monotonic, sleep

from allauth.account import forms as base
from allauth.account.adapter import get_adapter
from django import forms
from django.conf import settings
from django.core.validators import MaxLengthValidator
from django.db import transaction

from comandantes.idioma import t, t_luego

from . import limites
from .models import Aceptacion

VERSION_CONDICIONES = 1
CLAVE_MAXIMA = 128  # más larga solo sirve para hacer trabajar al servidor
RECORDAR = t_luego("Mantener la sesión abierta en este dispositivo")


def _correo(campo):
    campo.label = t("Correo")
    campo.widget.attrs.update({"placeholder": t("nombre@correo.com"), "data-falta": t("Escribe tu correo."), "autocapitalize": "none", "spellcheck": "false"})


def _clave(campo, etiqueta, nota="", maxima=None):
    campo.label, campo.help_text = etiqueta, nota
    campo.widget.attrs.pop("placeholder", None)
    campo.widget.attrs["data-falta"] = t("Escribe la contraseña.")
    if maxima:
        campo.validators.append(MaxLengthValidator(maxima))
        campo.widget.attrs["maxlength"] = str(maxima)


class Entrar(base.LoginForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _correo(self.fields["login"])
        _clave(self.fields["password"], t("Contraseña"))
        self.fields["remember"].label = RECORDAR


def recordar(request, si):
    request.session.set_expiry(settings.SESSION_COOKIE_AGE if si else 0)


class Condiciones(forms.Form):
    """Lo que tienen en común las dos formas de crear la cuenta."""

    acepto = forms.BooleanField(error_messages={"required": t_luego("Marca la casilla para crear la cuenta.")})

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["acepto"].widget.attrs["data-falta"] = t("Marca la casilla para crear la cuenta.")

    def try_save(self, request):
        recordar(request, self.cleaned_data["remember"])
        return super().try_save(request)

    def custom_signup(self, request, user):
        Aceptacion.objects.create(usuario=user, version=VERSION_CONDICIONES)


class Alta(Condiciones, base.SignupForm):
    remember = forms.BooleanField(label=RECORDAR, required=False)
    web = forms.CharField(required=False)  # trampa: una persona no la ve
    field_order = ["email", "password1", "remember", "acepto", "web"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _correo(self.fields["email"])
        _clave(self.fields["password1"], t("Contraseña"), t("Al menos 10 caracteres. Una frase corta vale y se recuerda mejor."), CLAVE_MAXIMA)

    def try_save(self, request):
        if self.cleaned_data["web"]:
            return None, get_adapter().respond_email_verification_sent(request, None)
        return super().try_save(request)

    @transaction.atomic
    def save(self, request):
        return super().save(request)


def _cifras(campo):
    campo.label = t("Código")
    campo.widget.attrs.update({"placeholder": "000000", "inputmode": "numeric", "maxlength": "9", "class": "codigo", "data-falta": t("Escribe las seis cifras.")})


class Codigo(base.ConfirmEmailVerificationCodeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _cifras(self.fields["code"])


class PedirCodigo(base.RequestReauthenticationCodeForm):
    """Solo hay un correo al que enviarlo: no se elige."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["recipient"].required = False
        self.fields["recipient"].widget = forms.HiddenInput()

    def clean(self):
        self.cleaned_data["recipient"] = self.fields["recipient"].choices[0][0]
        return super().clean()


class CodigoConfirmar(base.ConfirmReauthenticationCodeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _cifras(self.fields["code"])


class Recuperar(base.ResetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _correo(self.fields["email"])

    def clean(self):
        # Antes de mirar si hay cuenta: si solo fallara con las que existen, se sabría cuáles son.
        if not limites.queda(reserva=True):
            raise forms.ValidationError(t("Hoy ya no podemos enviar más correos. Prueba mañana."))
        return super().clean()

    def save(self, request, **kwargs):
        """Tarda siempre lo mismo: enviar el correo no debe notarse."""
        inicio = monotonic()
        correo = super().save(request, **kwargs)
        if settings.CUENTAS_ESPERA:
            sleep(max(0, settings.CUENTAS_ESPERA - (monotonic() - inicio)))
        return correo


class Nueva(base.ResetPasswordKeyForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        del self.fields["password2"]  # con «Ver» no hace falta escribirla dos veces
        _clave(self.fields["password1"], t("Contraseña nueva"), t("Al menos 10 caracteres. Una frase corta vale y se recuerda mejor."), CLAVE_MAXIMA)


class Confirmar(base.ReauthenticateForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _clave(self.fields["password"], t("Contraseña"))


class Cambiar(base.ChangePasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        del self.fields["password2"]
        _clave(self.fields["oldpassword"], t("Contraseña de ahora"))
        _clave(self.fields["password1"], t("Contraseña nueva"), t("Al menos 10 caracteres. Una frase corta vale y se recuerda mejor."), CLAVE_MAXIMA)


class Poner(base.SetPasswordForm):
    """La primera, para quien entraba solo con Google."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        del self.fields["password2"]
        _clave(self.fields["password1"], t("Contraseña"), t("Al menos 10 caracteres. Una frase corta vale y se recuerda mejor."), CLAVE_MAXIMA)


class OtroCorreo(base.AddEmailForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _correo(self.fields["email"])
        self.fields["email"].label = t("Correo nuevo")


class Borrar(Confirmar):
    copia = forms.BooleanField(label=t_luego("Dejar una copia de mis favoritos en este dispositivo"), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.user.has_usable_password():
            self.fields["password"].label = t("Tu contraseña, para confirmar")
        else:
            del self.fields["password"]  # ha confirmado antes con un código
