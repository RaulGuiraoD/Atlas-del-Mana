from django.db.models import prefetch_related_objects
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .artes import contexto as con_artes
from .artes import de as artes_de
from .busqueda import buscar
from .catalogo import filtros as catalogo
from .filtros import Filtros
from .models import Carta
from .motivos import motivos
from .nombres import por_nombre
from .parecidos import IDENTIFICADOR, NoValida, leer
from .parecidos import parecidos as buscar_parecidos
from .serializers import CartaSerializer


@api_view(["GET"])
def comandantes(request):
    filtros = Filtros(data={k: v for k, v in request.query_params.items() if k != "presupuesto"})
    filtros.is_valid(raise_exception=True)
    datos = filtros.validated_data
    total, grupos = buscar(datos)
    contexto = con_artes(datos["lang"], [c for grupo in grupos for c in grupo])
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
    prefetch_related_objects(cartas, "rasgos")
    datos = CartaSerializer(cartas, many=True, context={"lang": "en"}).data
    estilos = {c.oracle_id: [r.clave for r in c.rasgos.all() if r.grupo == "estilo"] for c in cartas}
    campos = ("oracle_id", "nombre", "nombre_en", "imagen", "url_scryfall")
    return Response([{k: c[k] for k in campos} | {"estilos": estilos[c["oracle_id"]]} for c in datos])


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
    hallados = buscar_parecidos(cartas, lang, 24)
    contexto = con_artes(lang, [c for c, _ in hallados])
    return Response({"parecidos": [
        {"carta": CartaSerializer(c, context=contexto).data, "coincide": coincide}
        for c, coincide in hallados
    ]})


@api_view(["GET"])
def artes(request):
    """Los artes de unas cartas, para los favoritos guardados en el navegador."""
    claves = request.query_params.get("cartas", "").split(",")
    if len(claves) > 50 or not all(IDENTIFICADOR.fullmatch(c) for c in claves):
        raise ValidationError({"cartas": "Se esperan de 1 a 50 oracle_id separados por comas."})
    cartas = list(Carta.objects.filter(oracle_id__in=claves).only("pk", "oracle_id"))
    halladas = artes_de(cartas)
    return Response({"artes": {c.oracle_id: halladas[c.pk] for c in cartas if c.pk in halladas}})
