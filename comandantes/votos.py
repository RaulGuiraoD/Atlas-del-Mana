"""«¿Cómo lo juegas tú?»: recibir votos, entender los escritos a mano y contarlos."""

import re
from collections import Counter
from difflib import get_close_matches

from django.conf import settings
from django.db import DatabaseError
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .estilos import ESTILOS
from .idioma import lista, t, traducir
from .memoria import cache
from .models import Rasgo, Voto
from .nombres import sin_acentos
from .sugerencias import Demasiadas, Rechazada, conexion
from .temas import basura, limpiar

MAXIMO_TEXTO = 60
MINIMO_VOTOS = 10  # con menos, los porcentajes engañan
MAXIMO_ESTILOS = 4  # por voto
POR_PERSONA = 30
# Sin cuenta, desde una misma conexión: a un comandante y en total. Caben una familia o una tienda, no quien borra cookies.
POR_CONEXION = 10
TOPE_CONEXION = 100
MAXIMO_DIA = 2000

# Cómo se dicen en la mesa, sin acentos. Para que se reconozcan más, basta con añadirlas aquí.
SINONIMOS = {
    "voltron": "21 de dano,dano de comandante,equipos,equipo,equipamiento,auras",
    "tokens": "token,fichas,ficha,go wide,criaturitas",
    "aggro": "agresivo,agro,combate,ataque,atacar,combates extra",
    "tribal": "tribu,typal,kindred,raza",
    "contadores": "contador,counters,1 1,proliferar,prolifera",
    "vehiculos": "vehiculo,coches,naves,vehicles",
    "aristocrats": "aristocratas,aristocrata,sacrificio,sacrificios,sacrificar,sacrifice,sac",
    "reanimator": "reanimar,reanimacion,cementerio,graveyard,recursion",
    "spellslinger": "hechizos,instantaneos,conjuros,spells,storm,tormenta",
    "enchantress": "encantamientos,encantamiento,enchantments",
    "artefactos": "artefacto,artifacts,tesoros,treasures",
    "tierras": "tierra,lands,landfall,aterrizaje",
    "blink": "flicker,parpadeo,etb,efectos de entrada",
    "lifegain": "vidas,ganar vidas,vida,ganar vida",
    "superfriends": "superamigos,planeswalkers,planeswalker,walkers",
    "big-mana": "bigmana,mucho mana,ramp,rampa,mana infinito",
    "robo": "robar,card draw,draw,robar cartas",
    "wheels": "ruedas,rueda,wheel,descarte,discard",
    "mill": "molino,moler,biblioteca,mazo rival",
    "copias": "copiar,clones,clonar,copia,clone",
    "theft": "robar criaturas,cartas ajenas,steal,quitar criaturas",
    "exilio": "exile,impulso,jugar desde el exilio",
    "control": "controlar,counterspell,contrahechizos,removal",
    "stax": "stacks,bloqueo,impuestos,prision,prison",
    "group-hug": "grouphug,abrazo,ayudar a todos",
    "group-slug": "groupslug,burn,dano directo,quemar,drenar,drain,pingers",
    "politica": "politico,politics,monarca,goad,incitar",
    "pillowfort": "defensa,defensivo,fortaleza,fuerte",
    "caos": "chaos,dados,moneda,monedas,azar",
    "combo": "combos,infinito,infinitos,cedh",
    "alt-win": "veneno,infect,infectar,poison,toxico,victoria alternativa,ganar sin dano",
}


def _frase(texto):
    return " ".join(re.findall(r"\w+", sin_acentos(texto)))


def _terminos():
    """{término: estilo}: el nombre oficial, los sinónimos y las razas, que son Tribal."""
    terminos = {}
    for es, en in Rasgo.objects.filter(grupo="raza").values_list("nombre_es", "nombre_en"):
        for nombre in filter(None, (es, en)):
            raza = _frase(nombre)
            for forma in (raza, raza + "s", raza + "es", raza[:-1] + "ces" if raza.endswith("z") else raza):
                terminos[forma] = "tribal"
    for clave, dichos in SINONIMOS.items():
        terminos |= dict.fromkeys([_frase(ESTILOS[clave].nombre), _frase(traducir(ESTILOS[clave].nombre, "en")), clave.replace("-", " "), *dichos.split(",")], clave)
    return terminos


def encajar(texto):
    """El estilo que nombra, o "". Si nombra varios, el primero; con el mismo principio, el más largo."""
    frase, terminos = _frase(texto), cache.get_or_set("votos-terminos", _terminos, 60 * 60)
    hallados = [(m.start(), -len(termino), clave) for termino, clave in terminos.items() if (m := re.search(rf"\b{termino}\b", frase))]
    if hallados:
        return min(hallados)[2]
    # Una letra bailada: «aristocrts».
    for palabra in frase.split():
        if len(palabra) > 4 and (cerca := get_close_matches(palabra, terminos, 1, 0.85)):
            return terminos[cerca[0]]
    return ""


def _leer(datos):
    elegidos = list(dict.fromkeys(e for e in datos.getlist("estilo") if e in ESTILOS))
    texto = limpiar(datos.get("texto", ""))
    if len(texto) < 3 and (texto or not elegidos):
        raise Rechazada(t("Elige un estilo o escribe cómo lo juegas."))
    if len(texto) > MAXIMO_TEXTO:
        raise Rechazada(t("Dilo en menos de {n} letras.", n=MAXIMO_TEXTO))
    if texto and (motivo := basura(texto)):
        raise Rechazada(t(motivo))
    if texto and (escrito := encajar(texto)) and escrito not in elegidos:
        elegidos.append(escrito)
    if len(elegidos) > MAXIMO_ESTILOS:
        raise Rechazada(t("Elige {n} estilos como mucho, contando el que escribas.", n=MAXIMO_ESTILOS))
    return {"estilo": ",".join(elegidos), "texto": texto}


def _cifrar(dia, *que):
    return salted_hmac("votos", "|".join(map(str, (dia, *que))), algorithm="sha256").hexdigest()


def huella_de(request, dia):
    """Quién vota, sin poder saberlo: distinta cada día y borrada cada noche.

    Con cuenta, la cuenta, entre desde donde entre. Sin ella, la conexión (la primera mitad, para los topes)
    y el navegador: los de una misma wifi tienen la misma IP.
    """
    usuario = getattr(request, "user", None)
    if usuario and usuario.is_authenticated:
        return _cifrar(dia, "cuenta", usuario.pk)
    ip, navegador = conexion(request), request.COOKIES.get(settings.CSRF_COOKIE_NAME, "")
    return _cifrar(dia, "conexion", ip)[:32] + _cifrar(dia, "navegador", ip, navegador)[:32]


def _comprobar_topes(request, carta, huella, dia):
    if Voto.objects.filter(huella=huella).count() >= POR_PERSONA:
        raise Demasiadas(t("Ya has votado mucho hoy. ¡Gracias! Vuelve mañana."))
    if Voto.objects.filter(dia=dia).count() >= MAXIMO_DIA:
        raise Demasiadas(t("Hoy ya no caben más votos. Prueba mañana."))
    if not request.user.is_authenticated:
        vecinos = Voto.objects.filter(huella__startswith=huella[:32])
        if vecinos.filter(carta=carta).count() >= POR_CONEXION or vecinos.count() >= TOPE_CONEXION:
            raise Demasiadas(t("Ya se ha votado mucho hoy desde esta conexión. Prueba mañana."))


def votar(request, carta):
    """Un voto por persona, comandante y día; votar otra vez lo cambia y, ese día, se puede quitar."""
    if request.POST.get("web"):  # campo oculto: solo lo rellenan los bots
        return
    if request.POST.get("quitar"):
        Voto.objects.filter(carta=carta, huella=huella_de(request, timezone.localdate())).delete()
        return
    campos = _leer(request.POST)
    olvidar_huellas()
    dia = timezone.localdate()
    huella = huella_de(request, dia)
    if not Voto.objects.filter(huella=huella, carta=carta).exists():
        _comprobar_topes(request, carta, huella, dia)
    Voto.objects.update_or_create(carta=carta, huella=huella, defaults=campos | {"dia": dia})


def olvidar_huellas():
    Voto.objects.filter(dia__lt=timezone.localdate()).exclude(huella="").update(huella="")


def repasar():
    """Vuelve a leer los que no se entendieron, por si hay sinónimos nuevos."""
    cache.delete("votos-terminos")
    cuantos = 0
    for voto in Voto.objects.exclude(texto=""):
        clave = encajar(voto.texto)
        if clave and clave not in voto.estilos and len(voto.estilos) < MAXIMO_ESTILOS:
            voto.estilo = ",".join([*voto.estilos, clave])
            voto.save(update_fields=["estilo"])
            cuantos += 1
    return cuantos


def recuento(request, carta):
    """Lo que enseña la página. Lo escrito a mano y sin reconocer nunca se publica."""
    try:
        entendidos = [v.estilos for v in Voto.objects.filter(carta=carta).exclude(estilo="").only("estilo")]
        mio = Voto.objects.filter(carta=carta, huella=huella_de(request, timezone.localdate())).first()
    except DatabaseError:  # la web se publica antes de crear la tabla
        return None
    # De cada cien personas, cuántas lo juegan así: como se eligen varios, suman más de 100.
    total, votos = len(entendidos), Counter(e for suyos in entendidos for e in suyos)
    suyos = [e for e in mio.estilos if e in ESTILOS] if mio else []
    filas = [{"clave": c, "nombre": ESTILOS[c].titulo, "por_ciento": round(n * 100 / total)}
             for c, n in sorted(votos.items(), key=lambda par: (-par[1], par[0])) if c in ESTILOS]
    return {
        "total": total, "minimo": MINIMO_VOTOS, "filas": filas[:6] if total >= MINIMO_VOTOS else [],
        "mio": lista([ESTILOS[e].titulo for e in suyos]) if suyos else mio and mio.texto,
        "mios": suyos, "tope": MAXIMO_ESTILOS,
    }
