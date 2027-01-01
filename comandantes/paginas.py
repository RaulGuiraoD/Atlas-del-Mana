"""Páginas web. Reutilizan la validación y la búsqueda de la API."""

from datetime import date
from math import ceil
from urllib.parse import urlencode

from django.core.paginator import Paginator
from django.http import Http404, QueryDict
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods

from . import cartas_es, precios
from .artes import contexto as con_artes
from .busqueda import POR_PAGINA, buscar
from .catalogo import filtros as catalogo
from .colores import tabla
from .comandante import estilos as sus_estilos
from .comandante import popularidad, por_direccion
from .curiosidades import curiosidades, del_color, uno_del_color
from .cuestionario import PREGUNTAS, elegidas, proponer
from .enlaces import edhrec
from .enlaces import pagina as direccion
from .estilos import ESTILOS
from .ficha import con_simbolos, ficha
from .filtros import Filtros
from .glosario import secciones
from .idioma import actual, lista, raiz, t
from .marcados import marcados, separados
from .memoria import Limite
from .models import Importacion, Popularidad, Sugerencia
from .motivos import afinidad, distintivos, motivos
from .nombres import por_nombre, quiza
from .paginacion import MAXIMO as ULTIMA
from .paginacion import leida, paginacion
from .parecidos import NoValida, leer
from .parecidos import parecidos as buscar_parecidos
from .popularidad import hay as hay_popularidad
from .serializers import CartaSerializer
from .sugerencias import MAXIMO, MINIMO, Rechazada, comandante, estilos_de, recibir
from .variados import MUESTRA
from .votos import recuento, votar


DESCRIPCION = ("Encuentra tu próximo comandante de Magic por colores, estilo de juego, mecánicas y más."
               " Más de tres mil, en español y gratis.")
# Listas largas que se muestran en carrusel.
CARRUSELES = ("raza", "habilidad", "mecanica", "coleccion", "anio")


def _parametros(consulta):
    """Junta las casillas marcadas como las espera la API."""
    datos = {}
    for clave in consulta:
        valores = [v for v in consulta.getlist(clave) if v]
        if not valores:
            continue
        if "any" in valores:
            datos[clave] = "any"
        else:
            datos[clave] = ("" if clave == "colores" else ",").join(valores)
    return datos


def demasiadas(request):
    aviso = {"titulo": t("Demasiadas peticiones"), "texto": t("Espera un minuto y vuelve a intentarlo.")}
    return render(request, "comandantes/aviso.html", aviso, status=429)


@require_GET
def inicio(request):
    if not Limite().allow_request(request, None):
        return demasiadas(request)

    filtros = catalogo(actual(), web=True)
    consulta = separados(request.GET, filtros)
    for filtro in filtros:
        filtro["marcados"] = consulta.getlist(filtro["clave"])
    contexto = {
        "exacto": request.GET.get("exacto", "1"),
        "obligatorios": [f for f in filtros if f["obligatorio"]],
        "opcionales": [f for f in filtros if not f["obligatorio"]],
        "resultados": None,
        "carruseles": CARRUSELES,
        "hay_torneos": any(f["clave"] == "popularidad" for f in filtros),
        "nombres_colores": tabla(actual()),
        "descripcion": t(DESCRIPCION),
        "oculta": bool(request.GET),
    }

    if "nombre" in request.GET:
        _por_nombre(request.GET["nombre"][:60], contexto)
        return _inicio(request, contexto)

    datos = _parametros(request.GET)
    datos.pop("lang", None)  # de enlaces antiguos
    editando = datos.pop("editar", None)
    if not any(f["clave"] == "presupuesto" for f in filtros):
        datos.pop("presupuesto", None)
    if numero := leida(datos.get("pagina")):
        datos["pagina"] = numero
    sorpresa = datos.pop("sorpresa", None) and not editando
    if sorpresa:
        # Lo que no se haya marcado da igual.
        for filtro in contexto["obligatorios"]:
            datos.setdefault(filtro["clave"], "any")
    if not editando and set(datos) - {"exacto"}:
        sin_marcar = [f for f in contexto["obligatorios"] if f["clave"] not in datos]
        faltan = [f["nombre"] for f in sin_marcar]
        contexto["faltan"] = [f["clave"] for f in sin_marcar]
        formulario = Filtros(data=datos | {"lang": actual()})
        if faltan:
            contexto["error"] = t("Te falta marcar: {filtros}.", filtros=", ".join(faltan))
        elif not formulario.is_valid():
            contexto["error"] = t("Hay alguna opción que no es válida. Revisa los filtros.")
        else:
            contexto["sorpresa"] = bool(sorpresa)
            contexto["todo_igual"] = not sorpresa and all(v == "any" for c, v in datos.items() if c not in ("exacto", "pagina"))
            contexto["marcados"] = marcados(consulta, filtros)
            _resultados(request, formulario.validated_data, contexto)
    return _inicio(request, contexto)


def _inicio(request, contexto):
    """Al compartir una búsqueda, la descripción cuenta lo que se ha buscado."""
    if contexto["resultados"] is not None:
        buscado = ", ".join(m["texto"] for m in contexto.get("marcados", []))
        total = contexto["total"]
        contexto["descripcion"] = t("{n} comandante" if total == 1 else "{n} comandantes", n=total) + (f": {buscado}" if buscado else "")
    return render(request, "comandantes/inicio.html", contexto)


def _por_nombre(texto, contexto):
    cartas = por_nombre(texto, POR_PAGINA + 1)
    hay_mas = len(cartas) > POR_PAGINA
    cartas = cartas[:POR_PAGINA]
    datos = CartaSerializer(cartas, many=True, context=con_artes(actual(), cartas, web=True)).data
    contexto.update(
        nombre=texto, total=len(cartas), hay_mas=hay_mas, sorpresa=False, compartir=urlencode({"nombre": texto}),
        quiza=[] if cartas else [(n, urlencode({"nombre": n})) for n in quiza(texto)],
        resultados=[{"cartas": [d], "edhrec": edhrec([c]), "ficha": ficha(c), "precio": precios.ficha(c, actual()), "texto": con_simbolos(d["texto"]), "traducida": actual() == "es" and cartas_es.propia(c)} for c, d in zip(cartas, datos)],
    )


@require_GET
def partida(request):
    if not Limite().allow_request(request, None):
        return demasiadas(request)
    return render(request, "comandantes/partida.html")


@require_GET
def favoritos(request):
    if not Limite().allow_request(request, None):
        return demasiadas(request)
    return render(request, "comandantes/favoritos.html")


@require_GET
def parecidos(request):
    if not Limite().allow_request(request, None):
        return demasiadas(request)
    try:
        cartas, estado = leer(request.GET.get("carta", "")), 404
    except NoValida:
        cartas, estado = None, 400
    if not cartas:
        return render(request, "comandantes/parecidos.html", status=estado)
    hallados = buscar_parecidos(cartas, actual(), 12)
    idioma = con_artes(actual(), [*cartas, *(c for c, _ in hallados)], web=True)
    datos = CartaSerializer(cartas, many=True, context=idioma).data
    contexto = {
        "nombre": lista([c["nombre"] for c in datos]),
        "origen": {"cartas": datos, "edhrec": edhrec(cartas)},
        "resultados": [
            {"cartas": [CartaSerializer(c, context=idioma).data], "edhrec": edhrec([c]), "coincide": coincide}
            for c, coincide in hallados
        ],
    }
    return render(request, "comandantes/parecidos.html", contexto)


@require_GET
def ir_a_comandante(request):
    """/comandante?carta=<id>, para quien solo conoce el identificador."""
    carta = comandante(request.GET.get("carta", ""))
    if not carta:
        raise Http404
    return redirect(raiz() + direccion(carta.nombre_en))


@require_http_methods(["GET", "HEAD", "POST"])
def un_comandante(request, trozo):
    if not Limite().allow_request(request, None):
        return demasiadas(request)
    carta = por_direccion(trozo)
    if not carta:
        raise Http404
    error, estado = None, 200
    if request.method == "POST":
        try:
            votar(request, carta)
            return redirect(f"{request.path}#votos")
        except Rechazada as rechazo:
            error, estado = str(rechazo), rechazo.estado
    votos = recuento(request, carta)
    estilos = sus_estilos(carta, [f["clave"] for f in votos["filas"]] if votos else [])
    datos = CartaSerializer(carta, context=con_artes(actual(), [carta], web=True)).data
    nombre = datos["nombre"].split(" // ")[0]
    nombres = [e["nombre"] for e in estilos]
    color = del_color(carta.identidad)
    resumen = t("{color} de valor de maná {n}", color=uno_del_color(carta.identidad), n=carta.valor_mana)
    if nombres:
        resumen += t(". Se juega como {estilos}", estilos=lista(nombres, "o"))
    contexto = {
        "nombre": nombre, "nombre_es": carta.nombre_es.split(" // ")[0], "color": color, "resumen": f"{resumen}.",
        "descripcion": t("{nombre}: cómo se juega, por qué, cuánto se ve en torneos y sus curiosidades. {resumen}.", nombre=nombre, resumen=resumen)[:300],
        "grupo": {"cartas": [datos], "edhrec": edhrec([carta])},
        "estilos": estilos, "otros": sorted(((c, e.titulo) for c, e in ESTILOS.items() if e.titulo not in nombres), key=lambda par: par[1]),
        "votos": votos, "error": error, "escrito": request.POST.get("texto", "")[:60],
        "popularidad": popularidad(carta), "curiosidades": curiosidades(carta), "precio": precios.ficha(carta, actual()),
    }
    contexto["marcados"] = request.POST.getlist("estilo") if error else votos["mios"] if votos else []
    contexto["abierto"] = error or not estilos or any(c in contexto["marcados"] for c, _ in contexto["otros"])
    return render(request, "comandantes/comandante.html", contexto, status=estado)


@require_GET
def cedh(request):
    """Lo más jugado en torneos, del primero al último: en solitario o en pareja."""
    if not Limite().allow_request(request, None):
        return demasiadas(request)
    if not hay_popularidad():
        return render(request, "comandantes/cedh.html")
    ver = "parejas" if request.GET.get("ver") == "parejas" else "solos"
    filas = Popularidad.objects.select_related("primera", "segunda").filter(segunda__isnull=ver == "solos")
    pagina = Paginator(filas, POR_PAGINA).get_page(leida(request.GET.get("pagina")))
    grupos = [([c for c in (f.primera, f.segunda) if c], f) for f in pagina]
    idioma = con_artes(actual(), [c for cartas, _ in grupos for c in cartas], web=True)
    fecha = Importacion.objects.filter(archivo="torneos").values_list("fecha", flat=True).first()
    contexto = {
        "ver": ver,
        "paginacion": paginacion(QueryDict(f"ver={ver}"), pagina.number, pagina.paginator.num_pages),
        "fecha": date.fromisoformat(fecha) if fecha else None,
        "resultados": [
            {"cartas": CartaSerializer(cartas, many=True, context=idioma).data, "edhrec": edhrec(cartas), "torneos": fila}
            for cartas, fila in grupos
        ],
    }
    return render(request, "comandantes/cedh.html", contexto)


@require_GET
def cuestionario(request):
    if not Limite().allow_request(request, None):
        return demasiadas(request)
    respuestas = elegidas(request.GET) if request.GET else None
    if respuestas:
        return redirect(f"{raiz()}/?" + urlencode(proponer(respuestas), doseq=True))
    preguntas = [(p, request.GET.getlist(p.clave)) for p in PREGUNTAS]
    contexto = {"preguntas": preguntas, "error": bool(request.GET)}
    return render(request, "comandantes/cuestionario.html", contexto)


@require_http_methods(["GET", "HEAD", "POST"])
def sugerencias(request):
    if not Limite().allow_request(request, None):
        return demasiadas(request)
    error, estado = None, 200
    if request.method == "POST":
        try:
            recibir(request)
            return redirect(f"{raiz()}/sugerencias?gracias=1")
        except Rechazada as rechazo:
            error, estado = str(rechazo), rechazo.estado
    datos = request.POST or request.GET
    carta = comandante(datos.get("carta", ""))
    sobre = "carta" if carta or datos.get("sobre") == "carta" else "general"
    contexto = {
        "sobre": sobre, "error": error, "gracias": "gracias" in request.GET and not error,
        "texto": datos.get("texto", "")[:MAXIMO[sobre]], "maximo": MAXIMO[sobre], "minimo": MINIMO,
        "carta": carta, "comandante": carta.nombre_en if carta else datos.get("comandante", "")[:100],
        "tiene": ",".join(sorted(estilos_de(carta))),
        "motivo": datos.get("motivo"), "motivos": {clave: t(nombre) for clave, nombre in Sugerencia.MOTIVOS.items()},
        "estilo": datos.get("estilo"), "estilos": sorted(((c, e.titulo) for c, e in ESTILOS.items()), key=lambda par: par[1]),
    }
    return render(request, "comandantes/sugerencias.html", contexto, status=estado)


def caducada(request, reason=""):
    """Un formulario sin el permiso de la página (CSRF)."""
    aviso = {"titulo": t("La página ha caducado"), "texto": t("Vuelve atrás, recárgala y envíalo otra vez. Hacen falta las cookies.")}
    return render(request, "comandantes/aviso.html", aviso, status=403)


@require_GET
def glosario(request):
    if not Limite().allow_request(request, None):
        return demasiadas(request)
    buscado = request.GET.get("q", "")[:50]
    contexto = {"buscado": buscado, "secciones": secciones(buscado, request.GET.get("tipo", ""))}
    return render(request, "comandantes/glosario.html", contexto)


def _resultados(request, datos, contexto):
    # La lista entera no ayuda a elegir. Los mismos todo el día: así no cambian al volver atrás.
    semilla = f"{timezone.localdate()} {datos['pagina']}" if contexto["todo_igual"] else None
    total, grupos = buscar(datos, al_azar=contexto["sorpresa"], semilla=semilla)
    variados = bool(semilla) and total > MUESTRA
    paginas = ceil(total / POR_PAGINA)
    if datos["pagina"] > paginas > 0 and not contexto["sorpresa"] and not variados:
        datos["pagina"] = paginas  # se ha pasado: la última
        total, grupos = buscar(datos)
    idioma = con_artes(actual(), [c for grupo in grupos for c in grupo], web=True)
    contexto["total"] = total
    contexto["resultados"] = [
        {"cartas": CartaSerializer(g, many=True, context=idioma).data, "motivos": razones,
         "afinidad": cuanto, "edhrec": edhrec(g)}
        for g, razones, cuanto in zip(grupos, distintivos(motivos(datos, grupos)), afinidad(datos, grupos))
    ]
    consulta = request.GET.copy()
    consulta.pop("pagina", None)
    consulta.pop("sorpresa", None)
    consulta.pop("lang", None)
    contexto["compartir"] = consulta.urlencode()
    contexto["otra"] = f"{consulta.urlencode()}&sorpresa=1"
    consulta["editar"] = "1"
    contexto["editar"] = consulta.urlencode()
    del consulta["editar"]
    if not total and datos["colores"] is not None and datos["exacto"] == "1":
        consulta["exacto"] = "0"
        contexto["ampliar"] = consulta.urlencode()
    if variados:
        contexto["variados"] = MUESTRA
        contexto["compartir"] = f"{consulta.urlencode()}&pagina={datos['pagina']}"
        contexto["otros"] = f"{consulta.urlencode()}&pagina={datos['pagina'] % ULTIMA + 1}"
    elif not contexto["sorpresa"]:
        contexto["paginacion"] = paginacion(consulta, datos["pagina"], paginas)
