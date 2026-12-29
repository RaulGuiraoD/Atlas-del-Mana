"""Ordena los resultados: primero lo que más encaja con lo marcado."""

from . import precios
from .filtros import GRUPOS
from .models import Carta
from .popularidad import en_tramo, puestos

FILTROS_CON_RASGOS = ("estilo", *GRUPOS)


def cumplidos(filtros):
    """Rasgos marcados que tiene cada carta: {carta: {(grupo, clave)}}."""
    marcados = {(g, v) for g in FILTROS_CON_RASGOS for v in filtros.get(g) or []}
    resultado = {}
    enlaces = Carta.rasgos.through.objects.filter(
        rasgo__grupo__in={g for g, _ in marcados}, rasgo__clave__in={v for _, v in marcados}
    )
    for carta, grupo, clave in enlaces.values_list("carta_id", "rasgo__grupo", "rasgo__clave"):
        if (grupo, clave) in marcados:
            resultado.setdefault(carta, set()).add((grupo, clave))
    return resultado


def estilos_por_carta(filtros):
    """Cuántos estilos tiene cada carta; solo importa si se ha elegido alguno."""
    total = {}
    if filtros.get("estilo"):
        enlaces = Carta.rasgos.through.objects.filter(rasgo__grupo="estilo")
        for carta in enlaces.values_list("carta_id", flat=True):
            total[carta] = total.get(carta, 0) + 1
    return total


def alternar(filas, encaje):
    """Entre las que encajan igual, cada carta sale una vez antes de repetirse con otra pareja."""
    vistas, vueltas = {}, []
    for lugar, fila in enumerate(filas):
        ids = fila[0]
        vueltas.append((encaje(fila), max(vistas.get(i, 0) for i in ids), lugar, ids))
        for i in ids:
            vistas[i] = vistas.get(i, 0) + 1
    return [ids for *_, ids in sorted(vueltas)]


def ordenar(filtros, sueltas, parejas):
    """Devuelve las claves de los resultados ya ordenadas: (id,) o (id, id)."""
    marcados, estilos = cumplidos(filtros), estilos_por_carta(filtros)
    popularidad = filtros.get("popularidad")
    puesto = puestos() if popularidad else {}

    def encaje(fila):
        ids, identidad, _ = fila
        juntos = set().union(*(marcados.get(i, set()) for i in ids))
        exacto = filtros["colores"] is None or identidad == filtros["colores"]
        return -len(juntos), not exacto, puesto.get(frozenset(ids), len(puesto) + 1)

    def peso(fila):
        ids, _, nombres = fila
        # En una pareja no cuenta la carta que no tiene el estilo.
        centrada = max((estilos[i] for i in ids if any(g == "estilo" for g, _ in marcados.get(i, ()))), default=0)
        return *encaje(fila), centrada, nombres

    filas = [((pk,), identidad, (nombre,)) for pk, identidad, nombre
             in sueltas.values_list("pk", "identidad", "nombre_en")]
    filas += [((a, b), identidad, (na, nb)) for a, b, identidad, na, nb in parejas.values_list(
        "primera_id", "segunda_id", "identidad", "primera__nombre_en", "segunda__nombre_en")]
    if popularidad:
        # Cuenta la pareja entera, no cada carta por su lado.
        filas = [f for f in filas if en_tramo(puesto.get(frozenset(f[0])), popularidad)]
    if presupuesto := filtros.get("presupuesto"):
        euros = precios.de()
        filas = [f for f in filas if precios.en_tramo(precios.suma(f[0], euros), presupuesto)]
    return alternar(sorted(filas, key=peso), encaje)
