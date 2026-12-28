from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .busqueda import buscar
from .catalogo import filtros as catalogo
from .filtros import Filtros
from .motivos import motivos
from .nombres import por_nombre
from .serializers import CartaSerializer


@api_view(["GET"])
def comandantes(request):
    filtros = Filtros(data=request.query_params)
    filtros.is_valid(raise_exception=True)
    datos = filtros.validated_data
    total, grupos = buscar(datos)
    contexto = {"lang": datos["lang"]}
    return Response(
        {
            "total": total,
            "pagina": datos["pagina"],
            "resultados": [
                {
                    "pareja": len(grupo) == 2,
                    "cartas": CartaSerializer(grupo, many=True, context=contexto).data,
                    "motivos": razones,
                }
                for grupo, razones in zip(grupos, motivos(datos, grupos))
            ],
        }
    )


@api_view(["GET"])
def filtros(request):
    lang = "en" if request.query_params.get("lang") == "en" else "es"
    return Response({"filtros": catalogo(lang)})


class LimiteNombres(AnonRateThrottle):
    # El autocompletado pide más a menudo que una búsqueda.
    scope = "nombres"
    rate = "120/min"


@api_view(["GET"])
@throttle_classes([LimiteNombres])
def nombres(request):
    cartas = por_nombre(request.query_params.get("q", ""), 8)
    datos = CartaSerializer(cartas, many=True, context={"lang": "es"}).data
    return Response([{k: c[k] for k in ("nombre", "nombre_en", "imagen", "url_scryfall")} for c in datos])
