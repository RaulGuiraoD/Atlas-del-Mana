"""Entrar con Google: qué se le pide, qué se guarda y a qué cuenta se une."""

from allauth.account.adapter import get_adapter
from allauth.account.forms import BaseSignupForm
from allauth.account.internal.userkit import filter_users_by_email
from allauth.account.models import EmailAddress
from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.socialaccount.forms import SignupForm
from allauth.socialaccount.models import SocialAccount
from allauth.socialaccount.providers.base import AuthError
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Error
from allauth.socialaccount.providers.oauth2.views import OAuth2CallbackView
from allauth.socialaccount.views import SignupView
from django import forms
from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.shortcuts import redirect
from django.urls import reverse

from comandantes.idioma import t

from .formularios import RECORDAR, Condiciones, recordar

DE_GOOGLE = ("@gmail.com", "@googlemail.com")


def conectada(usuario):
    return SocialAccount.objects.filter(user=usuario, provider="google").first()


class Google(GoogleOAuth2Adapter):
    def get_callback_url(self, request, app):
        """La que se apunta en Google: nunca la que diga la petición."""
        return settings.WEB + reverse("google_callback")

    def _decode_id_token(self, app, id_token):
        """Solo el número y el correo: lo demás se tira aquí."""
        ficha = super()._decode_id_token(app, id_token)
        correo = str(ficha.get("email") or "").lower()
        if not correo or not ficha.get("sub"):
            raise OAuth2Error("Sin correo o sin número")
        # Google solo responde de los correos que lleva él; otro pudo cambiar de dueño después de comprobarlo.
        fiable = ficha.get("email_verified") is True and (correo.endswith(DE_GOOGLE) or bool(ficha.get("hd")))
        return {"sub": ficha["sub"], "email": correo, "email_verified": fiable}

    def _fetch_user_info(self, access_token):
        raise OAuth2Error("Sin ficha")

    def complete_login(self, request, app, token, **kwargs):
        entrada = super().complete_login(request, app, token, **kwargs)
        entrada.account.extra_data = {"email": entrada.account.extra_data["email"]}
        return entrada


vuelta = OAuth2CallbackView.adapter_view(Google)


class AdaptadorGoogle(DefaultSocialAccountAdapter):
    def get_provider(self, request, provider, client_id=None):
        proveedor = super().get_provider(request, provider, client_id)
        proveedor.oauth2_adapter_class = Google
        return proveedor

    def get_connect_redirect_url(self, request, socialaccount):
        return get_adapter().get_password_change_redirect_url(request)

    def authenticate_by_email(self, sociallogin):
        """Se une a la que ya hay solo si el correo también está comprobado aquí."""
        encontrada = super().authenticate_by_email(sociallogin)
        if encontrada and EmailAddress.objects.filter(user=encontrada[0], email__iexact=encontrada[1], verified=True).exists():
            return encontrada
        return None

    def pre_social_login(self, request, sociallogin):
        if sociallogin.state.get("process") == "login" and sociallogin.state.get("recordar"):
            recordar(request, True)

    def on_authentication_error(self, request, provider, error=None, exception=None, extra_context=None):
        if error != AuthError.CANCELLED:
            get_adapter().add_message(request, messages.ERROR, message=t("No hemos podido entrar con Google. Prueba otra vez o usa tu correo."))
        raise ImmediateHttpResponse(redirect("cuenta_acceso" if request.user.is_authenticated else "account_login"))


class FormularioAlta(Condiciones, SignupForm):
    """La primera vez: el correo es el de Google y solo falta aceptar."""

    remember = forms.BooleanField(label=RECORDAR, required=False)
    field_order = ["email", "remember", "acepto"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].disabled = True  # lo que llegue escrito no cuenta
        self.fields["email"].widget = forms.HiddenInput()
        self.fields["remember"].initial = bool(self.sociallogin.state.get("recordar"))
        self.sobran = []

    def validate_unique_email(self, value):
        """Una cuenta sin verificar con este correo no es de nadie: la quita quien demuestra que es suyo."""
        if any(c.verified and c.email.lower() == value for c in self.sociallogin.email_addresses):
            cuentas = filter_users_by_email(value)
            if not any(c.is_staff or EmailAddress.objects.filter(user=c, verified=True).exists() for c in cuentas):
                self.sobran = cuentas
                return value
        return BaseSignupForm.validate_unique_email(self, value)

    @transaction.atomic
    def save(self, request):
        for cuenta in self.sobran:
            cuenta.delete()
        return super().save(request)


class Alta(SignupView):
    def get_authenticated_redirect_url(self):
        return reverse("cuenta_acceso")


alta = Alta.as_view(form_class=FormularioAlta, template_name="cuentas/google_crear.html")
