from django.contrib import admin
from django.http import HttpResponse
from django.urls import path
from django.utils import timezone

from .documento import documento
from .estilos import ESTILOS
from .models import Carta, Sugerencia, Voto


@admin.register(Carta)
class CartaAdmin(admin.ModelAdmin):
    list_display = ["nombre_en", "nombre_es", "identidad", "valor_mana", "pendiente_revision"]
    list_filter = ["pendiente_revision", "prohibida"]
    search_fields = ["nombre_en", "nombre_es"]


class PorEstilo(admin.SimpleListFilter):
    """Cada voto puede llevar varios, separados por comas."""

    title = parameter_name = "estilo"

    def lookups(self, request, model_admin):
        return [(clave, e.nombre) for clave, e in ESTILOS.items()]

    def queryset(self, request, votos):
        return votos.filter(estilo__regex=rf"(^|,){self.value()}(,|$)") if self.value() in ESTILOS else votos


@admin.register(Voto)
class VotoAdmin(admin.ModelAdmin):
    list_display = ["carta", "estilo", "texto", "dia"]
    list_filter = [PorEstilo, "dia"]
    list_select_related = ["carta"]
    search_fields = ["texto", "carta__nombre_en", "carta__nombre_es"]
    readonly_fields = ["carta", "texto", "dia"]
    exclude = ["huella"]

    def has_add_permission(self, request):
        return False


@admin.register(Sugerencia)
class SugerenciaAdmin(admin.ModelAdmin):
    """Solo se leen, se marcan como revisadas o se borran."""

    list_display = ["texto", "carta", "motivo", "estilo", "tema", "fecha", "revisada"]
    list_filter = ["revisada", "tema", "motivo"]
    list_select_related = ["carta"]
    search_fields = ["texto", "carta__nombre_en", "carta__nombre_es"]
    readonly_fields = ["texto", "carta", "motivo", "estilo", "fecha"]
    actions = ["marcar_revisadas"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Marcar como revisadas", permissions=["change"])
    def marcar_revisadas(self, request, elegidas):
        elegidas.update(revisada=True)

    def get_urls(self):
        return [path("documento/", self.admin_site.admin_view(self.documento)), *super().get_urls()]

    def documento(self, request):
        if not self.has_view_permission(request):
            return HttpResponse(status=403)
        nombre = f"sugerencias-{timezone.localdate()}.md"
        return HttpResponse(documento(), content_type="text/markdown; charset=utf-8",
                            headers={"Content-Disposition": f'attachment; filename="{nombre}"'})
