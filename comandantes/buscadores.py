"""Lo que leen los buscadores: robots.txt, el mapa del sitio y el icono."""

from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.templatetags.static import static
from django.views.decorators.http import require_GET

from .comandante import direcciones
from .idioma import INGLES
from .popularidad import hay as hay_popularidad

RUTAS = ("/", "/glosario", "/cedh", "/cuestionario", "/partida", "/guia", "/guia/comandantes", "/guia/jugar", "/guia/glosario", "/guia/tuyo", "/sugerencias", "/privacidad", "/cookies", "/condiciones")


@require_GET
def robots(request):
    lineas = ("User-agent: *", "Disallow: /admin/", "Disallow: /api/", "",
              f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}", "")
    return HttpResponse("\n".join(lineas), content_type="text/plain; charset=utf-8")


@require_GET
def mapa(request):
    rutas = [r for r in RUTAS if r != "/cedh" or hay_popularidad()]
    contexto = {"direcciones": [(request.build_absolute_uri(r), request.build_absolute_uri(INGLES + r)) for r in (*rutas, *sorted(direcciones()))]}
    return render(request, "comandantes/mapa.xml", contexto, content_type="application/xml")


@require_GET
def icono(request):
    return redirect(static("comandantes/logo/icono.png"), permanent=True)
