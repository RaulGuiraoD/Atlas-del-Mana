from django.apps import AppConfig
from django.contrib.admin import apps


class Cuentas(AppConfig):
    name = "cuentas"


class AdminSeguro(apps.AdminConfig):
    default = False
    default_site = "cuentas.administracion.Administracion"
