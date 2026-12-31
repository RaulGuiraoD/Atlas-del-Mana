from django.apps import AppConfig
from django.contrib.admin import apps


class Cuentas(AppConfig):
    name = "cuentas"

    def ready(self):
        from . import sesiones  # noqa: F401, sus avisos


class AdminSeguro(apps.AdminConfig):
    default = False
    default_site = "cuentas.administracion.Administracion"
