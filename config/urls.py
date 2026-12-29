from django.contrib import admin
from django.urls import include, path

from comandantes import buscadores, paginas

urlpatterns = [
    path("", paginas.inicio),
    path("glosario", paginas.glosario),
    path("cuestionario", paginas.cuestionario),
    path("partida", paginas.partida),
    path("parecidos", paginas.parecidos),
    path("comandante", paginas.ir_a_comandante),
    path("comandante/<slug:trozo>", paginas.un_comandante),
    path("favoritos", paginas.favoritos),
    path("cedh", paginas.cedh),
    path("sugerencias", paginas.sugerencias),
    path("robots.txt", buscadores.robots),
    path("sitemap.xml", buscadores.mapa),
    path("favicon.ico", buscadores.icono),
    path("admin/", admin.site.urls),
    path("api/", include("comandantes.urls")),
]
