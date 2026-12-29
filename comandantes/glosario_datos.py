"""Lo que dicen nuestras cartas de cada término: cuántas hay, sus colores y sus estilos."""

from collections import Counter, defaultdict
from urllib.parse import urlencode

from django.db.models import Q

from .colores import SUELTOS
from .estilos import ESTILOS
from .idioma import actual
from .models import Carta, Pareja
from .rasgos import CUALQUIERA
from .reglas import ORDEN_COLORES

MINIMO = 3  # con menos cartas, hablar de «lo habitual» engaña


def _busqueda(grupo, clave):
    datos = {"colores": "any", "mv": "any", "cantidad": "2" if grupo == "pareja" else "1", "estilo": "any"}
    return urlencode(datos | {grupo: clave})


def _colores(identidades):
    """Los dos más repetidos, si los tiene al menos un tercio."""
    cuenta = Counter(letra for i in identidades for letra in i)
    comunes = sorted(cuenta, key=lambda c: (-cuenta[c], ORDEN_COLORES.index(c)))[:2]
    return [{"letra": c, "nombre": SUELTOS[c][actual() == "en"].lower()} for c in comunes if cuenta[c] * 3 >= len(identidades)]


def _estilos(propias, estilos_de, globales, total, fuera):
    """Los que más se repiten aquí en comparación con el resto."""
    cuenta = Counter(e for carta in propias for e in estilos_de[carta] if e != fuera)
    claves = [e for e, n in cuenta.items() if n >= MINIMO and n * 4 >= len(propias)]
    claves.sort(key=lambda e: (-(cuenta[e] / len(propias)) / (globales[e] / total), e))
    return [ESTILOS[e].titulo for e in claves[:3]]


class Datos:
    def __init__(self):
        self.identidad = dict(
            Carta.objects.filter(puede_solo=True, prohibida=False).values_list("pk", "identidad")
        )
        self.cartas = defaultdict(lambda: defaultdict(set))
        filas = Carta.rasgos.through.objects.filter(rasgo__grupo__in=("estilo", "habilidad", "mecanica", "raza"))
        for carta, grupo, clave in filas.values_list("carta_id", "rasgo__grupo", "rasgo__clave"):
            if carta in self.identidad:
                self.cartas[grupo][clave].add(carta)
        self.estilos_de = defaultdict(list)
        for clave, cartas in self.cartas["estilo"].items():
            for carta in cartas:
                self.estilos_de[carta].append(clave)
        self.globales = {clave: len(cartas) for clave, cartas in self.cartas["estilo"].items()}

    def de(self, grupo, clave):
        if grupo == "pareja":
            total = Pareja.objects.filter(Q(primera__tipo_pareja=clave) | Q(segunda__tipo_pareja=clave)).count()
            return {"total": total, "colores": [], "estilos": [], "busqueda": _busqueda(grupo, clave)} if total else None
        propias = self.cartas[grupo].get(clave, set())
        if not propias:
            return None
        # Los cambiaformas salen al buscar cualquier raza.
        total = len(propias | self.cartas["raza"][CUALQUIERA]) if grupo == "raza" else len(propias)
        bastan = len(propias) >= MINIMO
        return {
            "total": total,
            "colores": _colores([self.identidad[c] for c in propias]) if bastan else [],
            "estilos": _estilos(propias, self.estilos_de, self.globales, len(self.identidad),
                                clave if grupo == "estilo" else "") if bastan else [],
            "busqueda": _busqueda(grupo, clave),
        }
