"""Recibir sugerencias: comprobarlas, limitar los envíos y guardarlas."""

from datetime import timedelta
from ipaddress import ip_address, ip_network

from django.utils import timezone
from django.utils.crypto import salted_hmac

from .estilos import ESTILOS
from .idioma import t
from .memoria import Limite
from .models import Carta, Envio, Sugerencia
from .nombres import por_nombre, sin_acentos
from .temas import basura, clasificar, limpiar

MINIMO = 10
MAXIMO = {"general": 500, "carta": 300}
POR_PERSONA = 3
MAXIMO_DIA = 100
DIAS_DUDOSAS = 30


class Rechazada(Exception):
    estado = 400


class Demasiadas(Rechazada):
    estado = 429


def estilos_de(carta):
    return set(carta.rasgos.filter(grupo="estilo").values_list("clave", flat=True)) if carta else set()


def comandante(ident, nombre=""):
    """El elegido en la lista o, sin JavaScript, el que se haya escrito."""
    carta = Carta.objects.filter(oracle_id=ident[:36]).first() if ident else None
    if carta or not nombre.strip():
        return carta
    buscado = sin_acentos(nombre.strip())
    halladas = por_nombre(nombre, 8)
    iguales = [c for c in halladas if buscado in (sin_acentos(c.nombre_en), sin_acentos(c.nombre_es))]
    return (iguales or (halladas if len(halladas) == 1 else [None]))[0]


def _comprobar(datos):
    """Lo que se va a guardar, o Rechazada con el motivo."""
    sobre = "carta" if datos.get("sobre") == "carta" else "general"
    texto = limpiar(datos.get("texto", ""))
    if len(texto) > MAXIMO[sobre]:
        raise Rechazada(t("El texto no puede pasar de {n} caracteres.", n=MAXIMO[sobre]))
    campos = {"texto": texto}
    if sobre == "carta":
        campos |= _de_carta(datos)
    corto = len(texto) < MINIMO
    if corto and (sobre == "general" or campos["motivo"] in ("dato", "otra")):
        raise Rechazada(t("Cuéntanos un poco más: al menos {n} letras.", n=MINIMO))
    if texto and (motivo := basura(texto)):
        raise Rechazada(t(motivo))
    if campos.get("estilo"):
        campos["tema"] = "estilos"
    elif campos.get("motivo") == "dato":
        campos["tema"] = "error"
    else:
        tema = clasificar(texto)
        # Con un comandante elegido ya se sabe que trata de Magic.
        campos["tema"] = "idea" if tema == "dudosa" and sobre == "carta" else tema
    return campos


def _de_carta(datos):
    nombre = datos.get("comandante", "")[:100]
    carta = comandante(datos.get("carta", ""), nombre)
    if not carta:
        raise Rechazada(t("No encuentro ese comandante. Elígelo en la lista." if nombre.strip() else "Elige un comandante."))
    motivo, estilo = datos.get("motivo"), datos.get("estilo")
    if motivo not in Sugerencia.MOTIVOS:
        raise Rechazada(t("Elige qué pasa con esa carta."))
    if motivo not in ("juego", "sobra"):
        return {"carta": carta, "motivo": motivo, "estilo": ""}
    if estilo not in ESTILOS:
        raise Rechazada(t("Elige un estilo."))
    if (estilo in estilos_de(carta)) == (motivo == "juego"):
        raise Rechazada(t("Ya aparece en {estilo}." if motivo == "juego" else "Ese comandante no aparece en {estilo}.", estilo=ESTILOS[estilo].titulo))
    return {"carta": carta, "motivo": motivo, "estilo": estilo}


def conexion(request):
    """La IP de quien visita; en IPv6, la de su casa."""
    # Vercel escribe la IP real; la primera es la del visitante.
    ip = (Limite().get_ident(request) or "").split(",")[0].strip()
    try:
        if ip_address(ip).version == 6:  # una casa tiene muchas direcciones con el mismo principio
            ip = str(ip_network(f"{ip}/64", strict=False))
    except ValueError:
        pass
    return ip


def huella_de(request, dia):
    """Distinta cada día y cifrada con la clave de la web: no permite saber la IP."""
    return salted_hmac("sugerencias", f"{dia}|{conexion(request)}", algorithm="sha256").hexdigest()


def recibir(request):
    datos = request.POST
    if datos.get("web"):  # campo oculto: solo lo rellenan los bots
        return
    campos = _comprobar(datos)
    limpiar_antiguas()
    dia = timezone.localdate()
    huella = huella_de(request, dia)
    suyas = Envio.objects.filter(huella=huella, dia=dia)
    if suyas.filter(**{f"sugerencia__{k}": v for k, v in campos.items()}).exists():
        return  # la misma dos veces no cuenta doble
    if suyas.count() >= POR_PERSONA:
        raise Demasiadas(t("Ya has enviado {n} sugerencias hoy. ¡Gracias! Vuelve mañana.", n=POR_PERSONA))
    if Envio.objects.filter(dia=dia).count() >= MAXIMO_DIA:
        raise Demasiadas(t("Hoy ya no caben más sugerencias. Prueba mañana."))
    Envio.objects.create(huella=huella, dia=dia, sugerencia=Sugerencia.objects.create(**campos))


def limpiar_antiguas():
    Envio.objects.filter(dia__lt=timezone.localdate()).delete()
    limite = timezone.now() - timedelta(days=DIAS_DUDOSAS)
    Sugerencia.objects.filter(tema="dudosa", revisada=False, fecha__lt=limite).delete()
