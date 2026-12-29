import json

from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from ..idioma import actual, traducir

register = template.Library()


@register.filter
def en_json(valor):
    """Para un atributo data-: la plantilla ya escapa las comillas."""
    return json.dumps(valor, ensure_ascii=False)


@register.simple_tag
def t(texto, **datos):
    """Un texto de la web en el idioma de la página. El texto es nuestro; lo que rellena los huecos se escapa."""
    return format_html(traducir(texto, actual()), **datos) if datos else mark_safe(traducir(texto, actual()))


@register.simple_tag
def cuantos(numero, uno, varios):
    """«1 mazo», «3 mazos»."""
    return format_html(traducir(uno if numero == 1 else varios, actual()), n=numero)


@register.filter
def traducido(texto):
    """Como `t`, para lo que llega en una variable: la plantilla lo escapa."""
    return traducir(texto, actual())
