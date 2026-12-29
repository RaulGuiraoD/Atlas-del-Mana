"""Moverse por una lista de páginas: extremos, vecinas, saltos y número escrito."""

SALTO = 10
# Con más páginas salen los saltos y la casilla del número.
LARGA = 15
MAXIMO = 1000


def leida(texto):
    """La página escrita, de 1 a MAXIMO; None si no es un número."""
    if not texto or not (texto.isascii() and texto.isdigit()):
        return None
    cifras = texto.lstrip("0") or "1"
    return MAXIMO if len(cifras) > 4 else min(int(cifras), MAXIMO)


def paginacion(consulta, pagina, paginas):
    """Los enlaces de `paginacion.html`; None donde ya no se puede ir más allá."""
    if paginas < 2:
        return None
    consulta = consulta.copy()
    consulta.pop("pagina", None)
    campos = [(clave, valor) for clave, valores in consulta.lists() for valor in valores]

    def ir(numero):
        numero = max(1, min(numero, paginas))
        if numero == pagina:
            return None
        consulta["pagina"] = numero
        return consulta.urlencode()

    return {
        "pagina": pagina, "paginas": paginas, "larga": paginas > LARGA, "campos": campos,
        "principio": ir(1), "atras": ir(pagina - SALTO), "anterior": ir(pagina - 1),
        "siguiente": ir(pagina + 1), "adelante": ir(pagina + SALTO), "final": ir(paginas),
    }
