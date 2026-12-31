import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from django.core.exceptions import ImproperlyConfigured
from django.utils.csp import CSP

BASE_DIR = Path(__file__).resolve().parent.parent

# Seguro por defecto: DEBUG solo si se pide.
DEBUG = os.environ.get("DEBUG") == "1"
EN_PRUEBAS = "test" in sys.argv

# Las cuentas (docs/diseno-cuentas.md). Se encienden cuando la base de datos tiene sus tablas.
CUENTAS = os.environ.get("CUENTAS") == "1"
CUENTAS_REGISTRO = os.environ.get("CUENTAS_REGISTRO", "1") == "1"
CORREOS_AL_DIA = 100
CORREOS_RESERVADOS = 30  # para recuperar contraseñas y avisos
CUENTAS_ESPERA = 0 if EN_PRUEBAS else 3  # segundos que tarda en responder «recuperar», haya cuenta o no
# La dirección que va en los correos: nunca la que diga la petición, que se puede falsear.
# Entrar con Google: solo si están sus dos claves.
GOOGLE_ID, GOOGLE_CLAVE = os.environ.get("GOOGLE_ID", ""), os.environ.get("GOOGLE_CLAVE", "")
GOOGLE = bool(GOOGLE_ID and GOOGLE_CLAVE)
WEB = os.environ.get("WEB") or ("http://localhost:8000" if DEBUG or EN_PRUEBAS else "https://el-atlas-del-mana.vercel.app")

SECRET_KEY = os.environ.get("SECRET_KEY", "")
if not SECRET_KEY:
    if not (DEBUG or EN_PRUEBAS):
        raise ImproperlyConfigured("Falta SECRET_KEY")
    SECRET_KEY = "solo-para-desarrollo"

ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
if os.environ.get("VERCEL"):
    ALLOWED_HOSTS.append(".vercel.app")

INSTALLED_APPS = [
    "cuentas.apps.AdminSeguro",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "comandantes",
    "cuentas",  # antes que allauth: sus plantillas mandan
    "allauth",
    "allauth.account",
    "allauth.mfa",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "allauth.account.middleware.AccountMiddleware",
]

ROOT_URLCONF = "config.urls"
CSRF_FAILURE_VIEW = "comandantes.paginas.caducada"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "comandantes.idioma.contexto",
                "cuentas.contexto.cuentas",
            ]
        },
    }
]


def base_de_datos(url):
    if not url:
        return {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}
    partes = urlparse(url)
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": partes.path.lstrip("/"),
        "USER": unquote(partes.username or ""),
        "PASSWORD": unquote(partes.password or ""),
        "HOST": partes.hostname or "",
        "PORT": partes.port or "",
        "OPTIONS": {k: v[0] for k, v in parse_qs(partes.query).items()},
    }


DATABASES = {"default": base_de_datos(os.environ.get("DATABASE_URL"))}

# La principal es común a todos los servidores: los límites de intentos no valen si cada uno cuenta lo suyo.
CACHES = {
    "default": {"BACKEND": "django.core.cache.backends.db.DatabaseCache", "LOCATION": "cuentas_cache", "OPTIONS": {"MAX_ENTRIES": 10000}},
    "memoria": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "memoria"},
}

AUTHENTICATION_BACKENDS = ["cuentas.adaptador.Entrada"]
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",  # las anteriores, que se pasan a Argon2 al entrar
]
_VALIDACION = "django.contrib.auth.password_validation."
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"{_VALIDACION}MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": f"{_VALIDACION}UserAttributeSimilarityValidator", "OPTIONS": {"user_attributes": ["email"]}},
    {"NAME": f"{_VALIDACION}CommonPasswordValidator"},
    {"NAME": f"{_VALIDACION}NumericPasswordValidator"},
]
LOGIN_URL = "account_login"
LOGIN_REDIRECT_URL = "account_email"
SESSION_EXPIRE_AT_BROWSER_CLOSE = True  # 14 días solo si se pide con la casilla
PASSWORD_RESET_TIMEOUT = 60 * 60
ACCOUNT_ADAPTER = "cuentas.adaptador.Adaptador"
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*"]
ACCOUNT_EMAIL_VERIFICATION = "mandatory"
ACCOUNT_EMAIL_VERIFICATION_BY_CODE_ENABLED = True
ACCOUNT_EMAIL_VERIFICATION_SUPPORTS_RESEND = 4
ACCOUNT_PREVENT_ENUMERATION = True
ACCOUNT_CHANGE_EMAIL = True  # uno por cuenta: el nuevo sustituye al de antes
ACCOUNT_EMAIL_UNKNOWN_ACCOUNTS = False
ACCOUNT_REAUTHENTICATION_REQUIRED = True
ACCOUNT_REAUTHENTICATION_METHODS = {"password", "code", "mfa"}  # el código, solo para quien no tiene contraseña
ACCOUNT_LOGIN_BY_CODE_TIMEOUT = 15 * 60  # el de confirmar quién eres: entrar con código no está encendido
ACCOUNT_SESSION_REMEMBER = None  # lo elige cada uno con su casilla
ACCOUNT_LOGIN_ON_PASSWORD_RESET = True
ACCOUNT_FORMS = {
    "login": "cuentas.formularios.Entrar",
    "signup": "cuentas.formularios.Alta",
    "confirm_email_verification_code": "cuentas.formularios.Codigo",
    "reset_password": "cuentas.formularios.Recuperar",
    "reset_password_from_key": "cuentas.formularios.Nueva",
    "reauthenticate": "cuentas.formularios.Confirmar",
    "change_password": "cuentas.formularios.Cambiar",
    "set_password": "cuentas.formularios.Poner",
}
ACCOUNT_RATE_LIMITS = {
    "signup": "5/h/ip",
    "login_failed": "10/m/ip,5/5m/key",
    "reset_password": "5/h/ip,3/h/key",
    "confirm_email": "1/m/key,5/d/key",
    "guardar": "60/m/user",
    "descargar": "10/h/user",
    "google": "20/m/ip",
}
SOCIALACCOUNT_ADAPTER = "cuentas.google.AdaptadorGoogle"
SOCIALACCOUNT_AUTO_SIGNUP = False  # antes hay que aceptar las condiciones
SOCIALACCOUNT_EMAIL_AUTHENTICATION = True  # se une a la cuenta con ese correo; cuándo, en cuentas/google.py
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True
SOCIALACCOUNT_PROVIDERS = {"google": {
    "APP": {"client_id": GOOGLE_ID, "secret": GOOGLE_CLAVE},
    "SCOPE": ["openid", "email"],  # ni nombre ni foto
    "AUTH_PARAMS": {"prompt": "select_account"},
    "OAUTH_PKCE_ENABLED": True,
}}
# El correo del proyecto. En local, sin configurar, los correos salen en la consola.
CORREO_USUARIO = os.environ.get("CORREO_USUARIO", "")
if DEBUG and not CORREO_USUARIO:
    MAILERS = {"default": {"BACKEND": "django.core.mail.backends.console.EmailBackend"}}
else:
    MAILERS = {"default": {"BACKEND": "django.core.mail.backends.smtp.EmailBackend", "OPTIONS": {
        "host": os.environ.get("CORREO_SERVIDOR", "smtp.gmail.com"), "port": int(os.environ.get("CORREO_PUERTO", "587")), "use_tls": True,
        "username": CORREO_USUARIO, "password": os.environ.get("CORREO_CLAVE", ""), "timeout": 10,
    }}}
DEFAULT_FROM_EMAIL = f"El Atlas del Maná <{CORREO_USUARIO or 'atlas@localhost'}>"

MFA_ADAPTER = "cuentas.adaptador.AdaptadorDosPasos"
MFA_TOTP_ISSUER = "El Atlas del Maná"
MFA_TOTP_TOLERANCE = 1  # 30 segundos de margen, por si el reloj del móvil no va fino

# El idioma va en la dirección: /en en inglés, sin nada en español.
LANGUAGE_CODE = "es"
LANGUAGES = [("es", "Español"), ("en", "English")]
TIME_ZONE = "Europe/Madrid"
USE_TZ = True
# Solo recursos propios y las imágenes de las cartas.
SECURE_CSP = {
    "default-src": [CSP.SELF],
    "img-src": [CSP.SELF, "https://cards.scryfall.io", "https://backs.scryfall.io"],
    "object-src": [CSP.NONE],
    "base-uri": [CSP.NONE],
    "form-action": [CSP.SELF],
    "frame-ancestors": [CSP.NONE],
}

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# API pública de solo lectura, sin sesiones y con límite de peticiones.
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_THROTTLE_CLASSES": ["comandantes.memoria.Limite"],
    "DEFAULT_THROTTLE_RATES": {"anon": "60/min"},
}

if not (DEBUG or EN_PRUEBAS):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
