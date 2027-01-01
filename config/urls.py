from django.conf.urls.i18n import i18n_patterns
from django.contrib import admin
from django.urls import include, path

from comandantes import buscadores, guia, legal, paginas

urlpatterns = [
    path("robots.txt", buscadores.robots),
    path("sitemap.xml", buscadores.mapa),
    path("favicon.ico", buscadores.icono),
    path("admin/", admin.site.urls),
    path("api/", include("comandantes.urls")),
    *i18n_patterns(
        path("", paginas.inicio),
        path("glosario", paginas.glosario),
        path("cuestionario", paginas.cuestionario),
        path("partida", paginas.partida),
        path("parecidos", paginas.parecidos),
        path("comandante", paginas.ir_a_comandante),
        path("comandante/<slug:trozo>", paginas.un_comandante),
        path("favoritos", paginas.favoritos),
        path("cedh", paginas.cedh),
        path("guia", guia.pagina),
        path("guia/<slug:clave>", guia.pagina),
        path("sugerencias", paginas.sugerencias),
        path("", include("cuentas.urls")),
        *(path(apartado, legal.pagina, {"apartado": apartado}) for apartado in legal.APARTADOS),
        prefix_default_language=False,
    ),
]

handler429 = "comandantes.paginas.demasiadas"  # lo usa allauth
