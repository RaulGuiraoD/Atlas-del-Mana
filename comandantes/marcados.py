"""Los filtros marcados, con el enlace para quitar cada uno."""


def marcados(consulta, filtros):
    lista = []
    for filtro in filtros:
        clave = filtro["clave"]
        nombres = {o["valor"]: o["nombre"] for o in filtro["opciones"]}
        valores = consulta.getlist(clave)
        if "any" in valores:
            continue
        for valor in valores:
            if valor not in nombres:
                continue
            texto = nombres[valor]
            if clave in ("mv", "cantidad", "fuerza", "resistencia", "game_changer", "popularidad"):
                texto = f"{filtro['nombre']}: {texto}"
            nueva = consulta.copy()
            resto = [v for v in valores if v != valor]
            if not resto and filtro["obligatorio"]:
                resto = ["any"]
            nueva.setlist(clave, resto)
            for sobra in ("pagina", "sorpresa", "lang"):
                nueva.pop(sobra, None)
            lista.append({"texto": texto, "quitar": nueva.urlencode()})
    return lista
