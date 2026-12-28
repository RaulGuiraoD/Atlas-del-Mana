from rest_framework.decorators import api_view
from rest_framework.response import Response

from .busqueda import buscar
from .catalogo import filtros as catalogo
from .filtros import Filtros
from .motivos import motivos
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
