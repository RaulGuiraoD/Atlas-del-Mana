"""Las sugerencias sin revisar en un documento para leer de una vez."""

import re
from collections import Counter, defaultdict

from django.utils import timezone

from .estilos import ESTILOS
from .models import Sugerencia
from .nombres import sin_acentos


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
    return "\n\n".join(partes) + "\n"
