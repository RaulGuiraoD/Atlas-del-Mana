from django.contrib import admin
from django.urls import include, path

from comandantes import paginas

urlpatterns = [
    path("", paginas.inicio),
    path("glosario", paginas.glosario),
    path("cuestionario", paginas.cuestionario),
    path("partida", paginas.partida),
    path("parecidos", paginas.parecidos),
    path("favoritos", paginas.favoritos),
    path("cedh", paginas.cedh),
    path("sugerencias", paginas.sugerencias),
    path("admin/", admin.site.urls),
    path("api/", include("comandantes.urls")),
]
