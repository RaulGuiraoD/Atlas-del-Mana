from rest_framework.decorators import api_view, throttle_classes
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .busqueda import buscar
from .catalogo import filtros as catalogo
from .filtros import Filtros
from .motivos import motivos
from .nombres import por_nombre
from .parecidos import NoValida, leer
from .parecidos import parecidos as buscar_parecidos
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


@api_view(["GET"])
def parecidos(request):
    lang = "en" if request.query_params.get("lang") == "en" else "es"
    try:
        cartas = leer(request.query_params.get("carta", ""))
    except NoValida:
        raise ValidationError({"carta": "Se espera un oracle_id, o dos separados por coma."})
    if not cartas:
        raise NotFound("No existe esa carta o pareja.")
    # De sobra: la web descarta las que ya son favoritas.
    return Response({"parecidos": [
        {"carta": CartaSerializer(c, context={"lang": lang}).data, "coincide": coincide}
        for c, coincide in buscar_parecidos(cartas, lang, 24)
    ]})
