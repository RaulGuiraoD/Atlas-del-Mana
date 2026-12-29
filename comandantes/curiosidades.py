"""Lo que un comandante tiene de raro, contado con nuestras cartas. Si no hay nada, no se dice nada."""

import re

from django.core.cache import cache

from .colores import COMBINACIONES
from .estilos import ESTILOS
from .idioma import actual, lista, t
from .models import Arte, Carta
from .parecidos import indice
from .reglas import ORDEN_COLORES, identidad

MAXIMO = 4
POCOS = 3  # con él incluido
GRUPO_MINIMO = 20
ANIOS_OLVIDO = 10
MUCHAS_ILUSTRACIONES = 8
RAREZAS = {"raza": "de tipo {nombre}", "habilidad": "con la habilidad {nombre}", "mecanica": "con la mecánica {nombre}"}
SUELTOS = {"W": "monoblancos", "U": "monoazules", "B": "mononegros", "R": "monorrojos", "G": "monoverdes"}
POR_LETRAS = {identidad(k): v for k, v in COMBINACIONES.items()}
PROTECCION = {"es": re.compile(r"protecci[oó]n contra ([^\n.,()]+)", re.IGNORECASE),
              "en": re.compile(r"protection from ([^\n.,()]+)", re.IGNORECASE)}


def del_color(letras):
    """«comandantes mononegros», «comandantes Rakdos»."""
    if not letras:
        return t("comandantes incoloros")
    if letras == ORDEN_COLORES:
        return t("comandantes de cinco colores")
    return t("comandantes {color}", color=t(SUELTOS.get(letras) or POR_LETRAS[letras]))


def uno_del_color(letras):
    if actual() == "en":
        grupo = del_color(letras).removesuffix("s")
        return grupo[0].upper() + grupo[1:]
    suelto = del_color(letras).replace("comandantes", "Comandante")
    return suelto.removesuffix("s") if len(letras) < 2 else suelto


def _juntar(cosas):
    return lista(cosas, "e" if re.match(r"h?i(?![aeo])", cosas[-1], re.IGNORECASE) else "y")


def _extras():
    """Fuerza y protecciones de cada candidata, que no están en el índice de parecidos."""
    datos = {}
    for pk, fuerza, texto in Carta.objects.filter(puede_solo=True, prohibida=False).values_list("pk", "fuerza", f"texto_{actual()}"):
        contra = {p.strip().lower() for p in PROTECCION[actual()].findall(texto)}
        datos[pk] = (int(fuerza) if fuerza.isdecimal() else None, contra)
    return datos


def grupo_de_color(carta, candidatas):
    return [pk for pk, (_, letras) in candidatas.items() if letras == set(carta.identidad)]


def curiosidades(carta):
    candidatas, rasgos, cuentas = indice()
    if carta.pk not in candidatas or len(candidatas) < GRUPO_MINIMO:
        return []
    extras = cache.get_or_set(f"curiosidades-{actual()}", _extras, 60 * 60)
    suyos = rasgos.get(carta.pk, set())
    grupo = grupo_de_color(carta, candidatas)
    campo = f"nombre_{actual()}"
    nombres = {(r.grupo, r.clave): getattr(r, campo) or r.nombre_en for r in carta.rasgos.all()}
    dichos = []

    def otros(pks):
        cartas = Carta.objects.filter(pk__in=[p for p in pks if p != carta.pk]).order_by("nombre_en")
        return _juntar([c.nombre_en.split(" // ")[0] for c in cartas])

    def compara(pks, solo, con, **datos):
        if len(pks) == 1:
            dichos.append(t(solo, **datos))
        elif len(pks) <= POCOS:
            dichos.append(t(con, otros=otros(pks), **datos))

    for contra in PROTECCION[actual()].findall(getattr(carta, f"texto_{actual()}")):
        contra = contra.strip()
        iguales = [pk for pk, (_, p) in extras.items() if contra.lower() in p]
        compara(iguales, "Ningún otro comandante tiene protección contra {contra}.",
                "Solo comparte la protección contra {contra} con {otros}.", contra=contra)

    for rasgo in sorted(suyos, key=lambda r: (cuentas[r], r)):
        if rasgo[0] in RAREZAS and cuentas[rasgo] <= POCOS and rasgo in nombres:
            que = t(RAREZAS[rasgo[0]], nombre=nombres[rasgo])
            iguales = [pk for pk in candidatas if rasgo in rasgos.get(pk, ())]
            compara(iguales, "No hay otro comandante {que}.", "Aparte de {otros}, no hay más comandantes {que}.", que=que)

    estilos = {r for r in suyos if r[0] == "estilo"}
    # Con más de tres estilos, casi cualquiera sería único.
    if len(grupo) >= GRUPO_MINIMO and 0 < len(estilos) <= 3:
        iguales = [pk for pk in grupo if estilos <= rasgos.get(pk, set())]
        varios = len(estilos) > 1
        verbos = ("reúne", "reúnen") if varios else ("se juega como", "se juegan como")
        compara(iguales, f"De los {{n}} {{color}}, ningún otro {verbos[0]} {{estilos}}.",
                f"De los {{n}} {{color}}, solo {{otros}} también {verbos[len(iguales) > 2]} {{estilos}}.",
                n=len(grupo), color=del_color(carta.identidad), estilos=_juntar(sorted(ESTILOS[clave].titulo for _, clave in estilos)))

    fuerza = extras[carta.pk][0]
    fuerzas = [extras[pk][0] for pk in grupo if extras[pk][0] is not None]
    if len(grupo) >= GRUPO_MINIMO and fuerza and fuerza == max(fuerzas) and fuerzas.count(fuerza) == 1:
        dichos.append(t("Con {fuerza} de fuerza, supera a todos los demás {color}.", fuerza=fuerza, color=del_color(carta.identidad)))

    anios = sorted(int(r.clave) for r in carta.rasgos.all() if r.grupo == "anio" and r.clave.isdecimal())
    if len(anios) > 1:
        hueco, antes, luego = max((b - a, a, b) for a, b in zip(anios, anios[1:]))
        if hueco >= ANIOS_OLVIDO:
            dichos.append(t("Pasó {n} años sin reimprimirse: de {antes} a {luego}.", n=hueco, antes=antes, luego=luego))

    ilustraciones = Arte.objects.filter(carta=carta).count()
    if ilustraciones >= MUCHAS_ILUSTRACIONES:
        dichos.append(t("Tiene {n} ilustraciones distintas.", n=ilustraciones))
    return dichos[:MAXIMO]
