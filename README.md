# Buscador de comandantes

Web para encontrar comandantes de **Magic: The Gathering** (formato Commander) respondiendo a unos filtros: colores, coste, uno o dos comandantes, estilo de juego y más. En español e inglés, gratis y sin registro.

## Estado

En desarrollo. Ya funcionan la importación de cartas, las parejas y la búsqueda por colores, valor de maná y número de comandantes.

## Tecnología

Python, Django, Django REST framework y PostgreSQL. Datos e imágenes de [Scryfall](https://scryfall.com).

## Ponerlo en marcha

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
export DEBUG=1
.venv/bin/python manage.py migrate
.venv/bin/python manage.py actualizar_cartas
.venv/bin/python manage.py runserver
```

Ejemplo: `http://localhost:8000/api/comandantes?colores=BG&mv=any&cantidad=1`

Más contexto para continuar el proyecto en [CLAUDE.md](CLAUDE.md).

## Aviso

Proyecto de aficionados no oficial, permitido por la Fan Content Policy. No aprobado ni respaldado por Wizards. Parte del material es propiedad de Wizards of the Coast. ©Wizards of the Coast LLC.
