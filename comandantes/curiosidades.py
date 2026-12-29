"""Lo que un comandante tiene de raro, contado con nuestras cartas. Si no hay nada, no se dice nada."""

import re

from django.core.cache import cache

from .colores import COMBINACIONES
from .estilos import ESTILOS
from .models import Arte, Carta
from .parecidos import indice
from .reglas import ORDEN_COLORES, identidad

MAXIMO = 4
POCOS = 3  # con él incluido
GRUPO_MINIMO = 20
ANIOS_OLVIDO = 10
MUCHAS_ILUSTRACIONES = 8
RAREZAS = {"raza": "de tipo {}", "habilidad": "con la habilidad {}", "mecanica": "con la mecánica {}"}
SUELTOS = {"W": "monoblancos", "U": "monoazules", "B": "mononegros", "R": "monorrojos", "G": "monoverdes"}
POR_LETRAS = {identidad(k): v for k, v in COMBINACIONES.items()}
PROTECCION = re.compile(r"protecci[oó]n contra ([^\n.,()]+)", re.IGNORECASE)


def del_color(letras):
    """«comandantes mononegros», «comandantes Rakdos»."""
    if not letras:
        return "comandantes incoloros"
    if letras == ORDEN_COLORES:
        return "comandantes de cinco colores"
    return f"comandantes {SUELTOS.get(letras) or POR_LETRAS[letras]}"


def uno_del_color(letras):
    suelto = del_color(letras).replace("comandantes", "Comandante")
    return suelto.removesuffix("s") if len(letras) < 2 else suelto


def _juntar(cosas):
    *primeras, ultima = cosas
    if not primeras:
        return ultima
    return f"{', '.join(primeras)} {'e' if re.match(r'h?i(?![aeo])', ultima, re.IGNORECASE) else 'y'} {ultima}"


def _extras():
    """Fuerza y protecciones de cada candidata, que no están en el índice de parecidos."""
    datos = {}
    for pk, fuerza, texto in Carta.objects.filter(puede_solo=True, prohibida=False).values_list("pk", "fuerza", "texto_es"):
        contra = {p.strip().lower() for p in PROTECCION.findall(texto)}
        datos[pk] = (int(fuerza) if fuerza.isdecimal() else None, contra)
    return datos


def grupo_de_color(carta, candidatas):
    return [pk for pk, (_, letras) in candidatas.items() if letras == set(carta.identidad)]


def curiosidades(carta):
    candidatas, rasgos, cuentas = indice()
    if carta.pk not in candidatas or len(candidatas) < GRUPO_MINIMO:
        return []
    extras = cache.get_or_set("curiosidades", _extras, 60 * 60)
    suyos = rasgos.get(carta.pk, set())
    grupo = grupo_de_color(carta, candidatas)
    nombres = {(r.grupo, r.clave): r.nombre_es or r.nombre_en for r in carta.rasgos.all()}
    dichos = []

    def otros(pks):
        cartas = Carta.objects.filter(pk__in=[p for p in pks if p != carta.pk]).order_by("nombre_en")
        return _juntar([(c.nombre_es or c.nombre_en).split(" // ")[0] for c in cartas])

    def compara(pks, solo, con):
        if len(pks) == 1:
            dichos.append(solo)
        elif len(pks) <= POCOS:
            dichos.append(con.format(otros=otros(pks)))

    for contra in PROTECCION.findall(carta.texto_es):
        contra = contra.strip()
        iguales = [pk for pk, (_, p) in extras.items() if contra.lower() in p]
        compara(iguales, f"Ningún otro comandante tiene protección contra {contra}.",
                f"Solo comparte la protección contra {contra} con {{otros}}.")

    for rasgo in sorted(suyos, key=lambda r: (cuentas[r], r)):
        if rasgo[0] in RAREZAS and cuentas[rasgo] <= POCOS and rasgo in nombres:
            que = RAREZAS[rasgo[0]].format(nombres[rasgo])
            iguales = [pk for pk in candidatas if rasgo in rasgos.get(pk, ())]
            compara(iguales, f"No hay otro comandante {que}.", f"Aparte de {{otros}}, no hay más comandantes {que}.")

    estilos = {r for r in suyos if r[0] == "estilo"}
    # Con más de tres estilos, casi cualquiera sería único.
    if len(grupo) >= GRUPO_MINIMO and 0 < len(estilos) <= 3:
        iguales = [pk for pk in grupo if estilos <= rasgos.get(pk, set())]
        lista = _juntar(sorted(ESTILOS[clave].nombre for _, clave in estilos))
        donde = f"De los {len(grupo)} {del_color(carta.identidad)}"
        verbo = "reúne" if len(estilos) > 1 else "se juega como"
        compara(iguales, f"{donde}, ningún otro {verbo} {lista}.", f"{donde}, solo {{otros}} también {'reúnen' if len(iguales) > 2 and len(estilos) > 1 else 'se juegan como' if len(iguales) > 2 else verbo} {lista}.")

    fuerza = extras[carta.pk][0]
    fuerzas = [extras[pk][0] for pk in grupo if extras[pk][0] is not None]
    if len(grupo) >= GRUPO_MINIMO and fuerza and fuerza == max(fuerzas) and fuerzas.count(fuerza) == 1:
        dichos.append(f"Con {fuerza} de fuerza, supera a todos los demás {del_color(carta.identidad)}.")

    anios = sorted(int(r.clave) for r in carta.rasgos.all() if r.grupo == "anio" and r.clave.isdecimal())
    if len(anios) > 1:
        hueco, antes, luego = max((b - a, a, b) for a, b in zip(anios, anios[1:]))
        if hueco >= ANIOS_OLVIDO:
            dichos.append(f"Pasó {hueco} años sin reimprimirse: de {antes} a {luego}.")

    ilustraciones = Arte.objects.filter(carta=carta).count()
    if ilustraciones >= MUCHAS_ILUSTRACIONES:
        dichos.append(f"Tiene {ilustraciones} ilustraciones distintas.")
    return dichos[:MAXIMO]
