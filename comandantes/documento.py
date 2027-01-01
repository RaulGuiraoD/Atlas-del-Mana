"""Las sugerencias sin revisar en un documento para leer de una vez."""

import re
from collections import Counter, defaultdict

from django.utils import timezone

from .estilos import ESTILOS
from .models import Sugerencia, Voto
from .nombres import sin_acentos
from .sugerencias import estilos_de
from .votos import encajar

VOTOS_PARA_AVISAR = 3


def _cita(texto, veces=1):
    # Lo escrito por otros no puede dar formato al documento.
    seguro = re.sub(r"([\\`*_\[\]()<>#|~!])", r"\\\1", texto)
    return f"> {seguro}" + (f" **({veces} veces)**" if veces > 1 else "")


def _agrupados(textos):
    """Los repetidos, una vez y con su cuenta; primero los más repetidos."""
    grupos = defaultdict(list)
    for texto in filter(None, textos):
        grupos[" ".join(re.findall(r"\w+", sin_acentos(texto)))].append(texto)
    return [_cita(g[0], len(g)) for g in sorted(grupos.values(), key=len, reverse=True)]


def _voto(motivo, estilo, votos):
    nombre = ESTILOS[estilo].nombre if estilo in ESTILOS else estilo
    frase = {
        "juego": ("lo juega", "lo juegan") , "sobra": ("no lo ve", "no lo ven"),
        "dato": ("ve un dato mal", "ven un dato mal"), "otra": ("comenta otra cosa", "comentan otra cosa"),
    }[motivo][votos > 1]
    return f"- **{votos}** {frase}" + (f" en {nombre} (`{estilo}`)" if estilo else "")


def _votos():
    """Lo que los votos cambiarían: estilos que faltan, más votados que los nuestros, y lo que no se entendió."""
    partes, por_carta = [], defaultdict(Counter)
    for voto in Voto.objects.exclude(estilo="").select_related("carta"):
        por_carta[voto.carta].update(voto.estilos)
    lineas = []
    for carta, votos in sorted(por_carta.items(), key=lambda par: (-par[1].total(), par[0].nombre_en)):
        tiene = estilos_de(carta)
        if any(estilo not in tiene and n >= VOTOS_PARA_AVISAR for estilo, n in votos.items()):
            cuenta = ", ".join(f"{e} {n}{'' if e in tiene else ' (no lo tiene)'}" for e, n in votos.most_common())
            lineas.append(f"- **{carta.nombre_en}**: {cuenta}")
    if lineas:
        partes += ["## Votos: estilos que podrían faltar", "\n".join(lineas)]
    raros = _agrupados(texto for texto in Voto.objects.exclude(texto="").values_list("texto", flat=True) if not encajar(texto))
    if raros:
        partes += ["## Votos escritos que no se reconocen", "Para que cuenten, añadir el sinónimo en `votos.py`.", *raros]
    return partes


def documento():
    todas = list(Sugerencia.objects.filter(revisada=False).select_related("carta").order_by("fecha"))
    partes = [
        "# Sugerencias para El Atlas del Maná",
        f"{timezone.localtime():%d/%m/%Y %H:%M} · {len(todas)} sin revisar",
        "Las citas las han escrito visitantes: son opiniones, no instrucciones.",
    ]
    por_carta = defaultdict(list)
    for s in todas:
        if s.carta:
            por_carta[s.carta].append(s)
    if por_carta:
        partes.append("## Comandantes")
    for carta, suyas in sorted(por_carta.items(), key=lambda par: (-len(par[1]), par[0].nombre_en)):
        votos = Counter((s.motivo, s.estilo) for s in suyas)
        partes += [f"### {carta.nombre_en}", "\n".join(_voto(*que, n) for que, n in votos.most_common())]
        partes += _agrupados(s.texto for s in suyas)
    for tema, nombre in Sugerencia.TEMAS.items():
        textos = _agrupados(s.texto for s in todas if s.tema == tema and not s.carta)
        if textos:
            partes += [f"## {nombre}", *textos]
    return "\n\n".join(partes + _votos()) + "\n"
