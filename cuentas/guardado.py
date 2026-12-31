"""Lo que la cuenta guarda del navegador: favoritos, artes y aspecto.

Del navegador solo se aceptan identificadores; nombres, imágenes y enlaces salen de nuestras tablas.
"""

import re
from datetime import datetime

from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac

from comandantes.models import Arte, Carta

from .models import ArteElegido, Favorito, Preferencias

FAVORITOS = 200
ARTES = 500
CAMBIOS = 1000
NOMBRES = {"atlas": "Atlas", "maldito": "Maldito", "abisal": "Abisal", "feerico": "Feérico", "estelar": "Estelar", "draconico": "Dracónico"}
GRIMORIOS = tuple(NOMBRES)
ID = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")


class NoValido(Exception):
    pass


def huella(usuario):
    """Para que el navegador sepa de qué cuenta es su copia sin apuntar de quién."""
    return salted_hmac("cuenta", str(usuario.pk), algorithm="sha256").hexdigest()[:16]


# Lo que llega

def _exigir(bien):
    if not bien:
        raise NoValido


def _id(valor):
    _exigir(isinstance(valor, str) and ID.fullmatch(valor))
    return valor


def _cartas(valor):
    _exigir(isinstance(valor, list) and 1 <= len(valor) <= 2)
    ids = [_id(v) for v in valor]
    _exigir(len(set(ids)) == len(ids))
    return ids


def _fecha(valor):
    """De milisegundos del navegador; si no tiene sentido, ahora."""
    ahora = timezone.now()
    if type(valor) is not int or not 0 < valor <= ahora.timestamp() * 1000:
        return ahora
    return datetime.fromtimestamp(valor / 1000, tz=ahora.tzinfo)


def _aspecto(valor):
    _exigir(isinstance(valor, dict) and valor.get("grimorio") in ("", *GRIMORIOS) and isinstance(valor.get("quieto"), bool))
    return valor["grimorio"], valor["quieto"]


def _revisar(cambio):
    _exigir(isinstance(cambio, dict))
    match cambio.get("tipo"):
        case "anade":
            return "anade", _cartas(cambio.get("cartas")), _fecha(cambio.get("fecha"))
        case "quita":
            return "quita", _cartas(cambio.get("cartas"))
        case "arte":
            arte = cambio.get("arte")
            return "arte", _id(cambio.get("carta")), None if arte is None else _id(arte)
        case "aspecto":
            return "aspecto", *_aspecto(cambio)
    raise NoValido


class Cuenta:
    """Lo guardado de alguien, mientras se cambia. Siempre dentro de una transacción."""

    def __init__(self, usuario, ids):
        self.usuario = usuario
        Preferencias.objects.get_or_create(usuario=usuario)
        # La fila hace de turno: dos dispositivos a la vez no se saltan los topes.
        self.preferencias = Preferencias.objects.select_for_update().get(usuario=usuario)
        self.cartas = dict(Carta.objects.filter(oracle_id__in=ids).values_list("oracle_id", "pk"))
        self.favoritos = {self._clave(f.carta_id, f.segunda_id): f.pk for f in Favorito.objects.filter(usuario=usuario)}

    @staticmethod
    def _clave(*pks):
        """Una pareja es la misma en cualquier orden."""
        return frozenset(pk for pk in pks if pk)

    def _pks(self, ids):
        pks = [self.cartas.get(i) for i in ids]
        return pks if all(pks) else None

    def esta(self, ids):
        pks = self._pks(ids)
        return bool(pks) and self._clave(*pks) in self.favoritos

    def anade(self, ids, fecha):
        """Falso si no ha entrado."""
        pks = self._pks(ids)
        if not pks:
            return False
        if self._clave(*pks) in self.favoritos:
            return True
        if len(self.favoritos) >= FAVORITOS:
            return False
        nuevo = Favorito.objects.create(usuario=self.usuario, carta_id=pks[0], segunda_id=pks[1] if len(pks) == 2 else None, fecha=fecha)
        self.favoritos[self._clave(*pks)] = nuevo.pk
        return True

    def quita(self, ids):
        pks = self._pks(ids)
        pk = self.favoritos.pop(self._clave(*pks), None) if pks else None
        if pk:
            Favorito.objects.filter(pk=pk).delete()
        return True

    def arte(self, carta, arte):
        """El de siempre se guarda como ninguno."""
        pk = self.cartas.get(carta)
        if not pk:
            return False
        elegidos = ArteElegido.objects.filter(usuario=self.usuario)
        if arte is None:
            elegidos.filter(carta_id=pk).delete()
            return True
        if not Arte.objects.filter(carta_id=pk, ilustracion=arte).exists():
            return False
        ArteElegido.objects.update_or_create(usuario=self.usuario, carta_id=pk, defaults={"arte": arte})
        # Al pasarse del tope se olvida el más antiguo.
        sobran = list(elegidos.order_by("-pk").values_list("pk", flat=True)[ARTES:])
        if sobran:
            elegidos.filter(pk__in=sobran).delete()
        return True

    def aspecto(self, grimorio, quieto):
        self.preferencias.grimorio, self.preferencias.fondo_quieto = grimorio, quieto
        self.preferencias.save(update_fields=["grimorio", "fondo_quieto"])
        return True


@transaction.atomic
def cambiar(usuario, cambios):
    """Aplica los cambios en orden. Cierto si alguno no ha entrado y el navegador debe volver a leer."""
    _exigir(isinstance(cambios, list) and 0 < len(cambios) <= CAMBIOS)
    revisados = [_revisar(c) for c in cambios]
    ids = {i for tipo, *datos in revisados if tipo != "aspecto" for i in (datos[0] if isinstance(datos[0], list) else [datos[0]])}
    cuenta = Cuenta(usuario, ids)
    hechos = [getattr(cuenta, tipo)(*datos) for tipo, *datos in revisados]
    return not all(hechos)


@transaction.atomic
def sumar(usuario, suma):
    """Lo que había en el navegador al entrar. En artes y aspecto manda la cuenta. Dice qué es nuevo, para poder deshacerlo."""
    _exigir(isinstance(suma, dict))
    favoritos, artes, aspecto = suma.get("favoritos"), suma.get("artes"), suma.get("aspecto")
    _exigir(isinstance(favoritos, list) and len(favoritos) <= FAVORITOS and all(isinstance(f, dict) for f in favoritos))
    _exigir(isinstance(artes, dict) and len(artes) <= ARTES)
    favoritos = sorted(((_fecha(f.get("fecha")), _cartas(f.get("cartas"))) for f in favoritos), key=lambda f: f[0], reverse=True)
    artes = {_id(c): _id(a) for c, a in artes.items()}
    aspecto = _aspecto(aspecto) if aspecto is not None else None

    cuenta = Cuenta(usuario, {*artes, *(i for _, ids in favoritos for i in ids)})
    nuevos, fuera = {"favoritos": [], "artes": [], "aspecto": False}, 0
    for fecha, ids in favoritos:
        if cuenta.esta(ids):
            continue
        if cuenta.anade(ids, fecha):
            nuevos["favoritos"].append(ids)
        else:
            fuera += 1
    elegidas = set(ArteElegido.objects.filter(usuario=usuario).values_list("carta__oracle_id", flat=True))
    for una, arte in list(artes.items())[:max(0, ARTES - len(elegidas))]:
        if una not in elegidas and cuenta.arte(una, arte):
            nuevos["artes"].append(una)
    if aspecto and not cuenta.preferencias.grimorio:
        cuenta.aspecto(*aspecto)
        nuevos["aspecto"] = bool(aspecto[0])
    return {"nuevos": nuevos, "fuera": fuera}


def _carta(c):
    return {"id": c.oracle_id, "nombre": c.nombre_en, "imagen": c.imagen, "url": c.url_scryfall}


def leer(usuario):
    preferencias, _ = Preferencias.objects.get_or_create(usuario=usuario)
    hoy = timezone.localdate()
    if preferencias.ultimo_uso != hoy:
        Preferencias.objects.filter(pk=preferencias.pk).update(ultimo_uso=hoy)
    elegidos = dict(ArteElegido.objects.filter(usuario=usuario).values_list("carta_id", "arte"))
    artes = {
        a.carta.oracle_id: {"id": a.ilustracion, "imagen": a.imagen, "dorso": a.imagen_dorso}
        for a in Arte.objects.filter(carta__in=elegidos, ilustracion__in=elegidos.values()).select_related("carta") if elegidos[a.carta_id] == a.ilustracion
    }
    return {
        "cuenta": huella(usuario),
        "favoritos": [
            {"fecha": int(f.fecha.timestamp() * 1000), "cartas": [_carta(c) for c in (f.carta, f.segunda) if c]}
            for f in Favorito.objects.filter(usuario=usuario).select_related("carta", "segunda")
        ],
        "artes": artes,
        "aspecto": {"grimorio": preferencias.grimorio, "quieto": preferencias.fondo_quieto} if preferencias.grimorio else None,
    }
