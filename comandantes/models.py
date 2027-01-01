from django.db import models


class Rasgo(models.Model):
    """Valor por el que se puede filtrar: raza, habilidad, colección..."""

    grupo = models.CharField(max_length=20)
    clave = models.CharField(max_length=60)
    nombre_en = models.CharField(max_length=120)
    nombre_es = models.CharField(max_length=120, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["grupo", "clave"], name="rasgo_unico")]

    def __str__(self):
        return f"{self.grupo}: {self.nombre_en}"


class Carta(models.Model):
    oracle_id = models.CharField(max_length=36, unique=True)
    nombre_en = models.CharField(max_length=200, db_index=True)
    tipo_en = models.CharField(max_length=200)
    texto_en = models.TextField(blank=True)
    nombre_es = models.CharField(max_length=200, blank=True)
    tipo_es = models.CharField(max_length=200, blank=True)
    texto_es = models.TextField(blank=True)

    identidad = models.CharField(max_length=5, blank=True, db_index=True)
    valor_mana = models.PositiveSmallIntegerField(db_index=True)
    fuerza = models.CharField(max_length=10, blank=True)
    resistencia = models.CharField(max_length=10, blank=True)
    rareza = models.CharField(max_length=20)
    palabras_clave = models.JSONField(default=list)
    game_changer = models.BooleanField(default=False)
    prohibida = models.BooleanField(default=False)
    edicion = models.CharField(max_length=10)
    imagen = models.URLField(max_length=300, blank=True)
    url_scryfall = models.URLField(max_length=300)
    # db_default: una importación con el código anterior no falla.
    imagen_dorso = models.URLField(max_length=300, blank=True, db_default="")

    rasgos = models.ManyToManyField(Rasgo, related_name="cartas", blank=True)

    # Falso en los trasfondos, que solo acompañan.
    puede_solo = models.BooleanField(default=True)
    es_trasfondo = models.BooleanField(default=False)
    es_doctor = models.BooleanField(default=False)
    tipo_pareja = models.CharField(max_length=20, blank=True)
    detalle_pareja = models.CharField(max_length=200, blank=True)

    # Dato propio: la actualización nunca lo pisa.
    pendiente_revision = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre_en"]

    def __str__(self):
        return self.nombre_en


class Arte(models.Model):
    """Una ilustración distinta de una carta. Tabla derivada, como las parejas."""

    carta = models.ForeignKey(Carta, models.CASCADE, related_name="artes")
    ilustracion = models.CharField(max_length=36)
    # El que sale si no se elige otro.
    principal = models.BooleanField(default=False)
    imagen = models.URLField(max_length=300)
    imagen_dorso = models.URLField(max_length=300, blank=True)
    coleccion = models.CharField(max_length=120)
    fecha = models.CharField(max_length=10)

    class Meta:
        ordering = ["-principal", "-fecha", "pk"]
        constraints = [models.UniqueConstraint(fields=["carta", "ilustracion"], name="arte_unico")]


class Pareja(models.Model):
    """Tabla derivada: se recalcula en cada actualización."""

    primera = models.ForeignKey(Carta, models.CASCADE, related_name="+")
    segunda = models.ForeignKey(Carta, models.CASCADE, related_name="+")
    identidad = models.CharField(max_length=5, blank=True, db_index=True)

    class Meta:
        ordering = ["primera__nombre_en", "segunda__nombre_en"]


class Popularidad(models.Model):
    """Lo más jugado en torneos cEDH. Tabla derivada: solo totales, sin datos de jugadores."""

    puesto = models.PositiveIntegerField(unique=True)
    primera = models.ForeignKey(Carta, models.CASCADE, related_name="+")
    segunda = models.ForeignKey(Carta, models.CASCADE, related_name="+", null=True)
    mazos = models.PositiveIntegerField()

    class Meta:
        ordering = ["puesto"]


class Precio(models.Model):
    """El de la edición más barata. Tabla derivada: se rehace cada día."""

    carta = models.OneToOneField(Carta, models.CASCADE, related_name="+")
    euros = models.DecimalField(max_digits=9, decimal_places=2)
    # Su número en Cardmarket, para el enlace.
    cardmarket = models.PositiveIntegerField(null=True)


class Importacion(models.Model):
    """Fecha de cada archivo de Scryfall ya importado, de los torneos y de los precios."""

    archivo = models.CharField(max_length=30, unique=True)
    fecha = models.CharField(max_length=40)


class Sugerencia(models.Model):
    """Lo que propone un visitante. Sin nombre, correo ni IP."""

    TEMAS = {
        "error": "Errores", "estilos": "Estilos", "buscador": "Buscador",
        "diseno": "Diseño", "idea": "Ideas nuevas", "dudosa": "Dudosas",
    }
    MOTIVOS = {
        "juego": "Lo juego en este estilo", "sobra": "Este estilo no le toca",
        "dato": "Hay un dato mal", "otra": "Otra cosa",
    }

    tema = models.CharField(max_length=10, choices=TEMAS)
    carta = models.ForeignKey(Carta, models.CASCADE, null=True, blank=True, related_name="sugerencias")
    motivo = models.CharField(max_length=10, choices=MOTIVOS, blank=True)
    estilo = models.CharField(max_length=60, blank=True)
    texto = models.CharField(max_length=500, blank=True)
    fecha = models.DateTimeField(auto_now_add=True)
    revisada = models.BooleanField(default=False)

    class Meta:
        ordering = ["-fecha"]

    def __str__(self):
        return f"{self.get_tema_display()} · {self.carta or self.texto[:40]}"


class Envio(models.Model):
    """Quién ha enviado hoy, para los límites. Se borra cada día."""

    huella = models.CharField(max_length=64, db_index=True)
    dia = models.DateField(db_index=True)
    sugerencia = models.ForeignKey(Sugerencia, models.CASCADE, related_name="+")


class Voto(models.Model):
    """Cómo juega alguien a un comandante. La huella solo dura el día."""

    carta = models.ForeignKey(Carta, models.CASCADE, related_name="votos")
    # Hasta cuatro, separados por comas: una fila es una persona. Vacío si lo escribió a mano y no se reconoce.
    estilo = models.CharField(max_length=60, blank=True)
    texto = models.CharField(max_length=60, blank=True)
    huella = models.CharField(max_length=64, blank=True, db_index=True)
    dia = models.DateField(db_index=True)

    class Meta:
        ordering = ["-dia", "-pk"]
        constraints = [models.UniqueConstraint(fields=["carta", "huella"], condition=~models.Q(huella=""), name="voto_unico")]

    def __str__(self):
        return f"{self.carta} · {self.estilo or self.texto}"

    @property
    def estilos(self):
        return self.estilo.split(",") if self.estilo else []
