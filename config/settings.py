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
LOGIN_REDIRECT_URL = "/"
ACCOUNT_ADAPTER = "cuentas.adaptador.Adaptador"
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*"]
ACCOUNT_EMAIL_VERIFICATION = "mandatory"
ACCOUNT_EMAIL_VERIFICATION_BY_CODE_ENABLED = True
ACCOUNT_PREVENT_ENUMERATION = True
ACCOUNT_EMAIL_UNKNOWN_ACCOUNTS = False
ACCOUNT_REAUTHENTICATION_REQUIRED = True
ACCOUNT_REAUTHENTICATION_METHODS = {"password", "mfa"}
ACCOUNT_SESSION_REMEMBER = None  # lo elige cada uno con su casilla
ACCOUNT_LOGOUT_REDIRECT_URL = "/"
ACCOUNT_RATE_LIMITS = {
    "signup": "5/h/ip",
    "login_failed": "10/m/ip,5/5m/key",
    "reset_password": "5/h/ip,3/h/key",
}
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
