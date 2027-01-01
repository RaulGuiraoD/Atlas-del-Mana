"""Lo que se guarda de cada cuenta. El correo y la contraseña están en el usuario de Django."""

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from comandantes.models import Carta


class Favorito(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="favoritos")
    carta = models.ForeignKey(Carta, models.CASCADE, related_name="+")
    segunda = models.ForeignKey(Carta, models.CASCADE, related_name="+", null=True, blank=True)
    fecha = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-fecha", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["usuario", "carta"], condition=Q(segunda=None), name="favorito_unico"),
            models.UniqueConstraint(fields=["usuario", "carta", "segunda"], name="favorito_pareja_unico"),
        ]


class ArteElegido(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="artes")
    carta = models.ForeignKey(Carta, models.CASCADE, related_name="+")
    # El identificador y no la fila: la tabla de artes se rehace al actualizar las cartas.
    arte = models.CharField(max_length=36)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["usuario", "carta"], name="arte_elegido_unico")]


class Preferencias(models.Model):
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, models.CASCADE, related_name="preferencias")
    grimorio = models.CharField(max_length=20, blank=True)
    fondo_quieto = models.BooleanField(default=False)
    ultimo_uso = models.DateField(auto_now_add=True, db_index=True)
    contrasena_cambiada = models.DateField(null=True, blank=True)
    aviso_borrado = models.DateField(null=True, blank=True)  # cuándo se avisó de que se borraría por no usarla


class Perfil(models.Model):
    """Lo que alguien quiera poner: nada es obligatorio y solo lo ve su dueño."""

    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, models.CASCADE, related_name="perfil")
    apodo = models.CharField(max_length=20, blank=True)
    avatar = models.CharField(max_length=20, blank=True)


class Aceptacion(models.Model):
    """Qué condiciones aceptó y cuándo."""

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="aceptaciones")
    version = models.PositiveSmallIntegerField()
    fecha = models.DateTimeField(auto_now_add=True)


class Sesion(models.Model):
    """Para enseñar las sesiones abiertas y poder cerrarlas. Sin IP."""

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="sesiones")
    clave = models.CharField(max_length=40, unique=True)
    navegador = models.CharField(max_length=60, blank=True)
    abierta = models.DateTimeField(auto_now_add=True)
    ultimo_uso = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-ultimo_uso"]


class CorreosDelDia(models.Model):
    """Cuántos correos han salido hoy; a quién, no se apunta."""

    dia = models.DateField(unique=True)
    cantidad = models.PositiveIntegerField(default=0)


class Contador(models.Model):
    """La tabla de la caché común, con las columnas que espera Django. Lleva los límites de intentos."""

    cache_key = models.CharField(max_length=255, primary_key=True)
    value = models.TextField()
    expires = models.DateTimeField(db_index=True)

    class Meta:
        db_table = "cuentas_cache"
