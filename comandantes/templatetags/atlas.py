import json

from django import template

register = template.Library()


@register.filter
def en_json(valor):
    """Para un atributo data-: la plantilla ya escapa las comillas."""
    return json.dumps(valor, ensure_ascii=False)
