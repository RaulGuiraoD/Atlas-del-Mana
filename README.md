# El Atlas del Maná

Compendio de Commander.

Web para encontrar comandantes de **Magic: The Gathering** (formato Commander) respondiendo a unos filtros: colores, coste, uno o dos comandantes, estilo de juego y más. En español e inglés, gratis y sin necesidad de registrarse.

**Web:** https://el-atlas-del-mana.vercel.app

## Qué hace

- Buscar comandantes por filtros o por nombre, con «Ayúdame a elegir» si no sabes por dónde empezar.
- Glosario de estilos, habilidades, mecánicas y razas.
- Partida al azar: el azar decide con qué comandante juega cada uno.
- Favoritos guardados en el dispositivo, sin necesidad de cuenta, y comandantes parecidos a cada uno.
- Lo más jugado en torneos competitivos (cEDH).
- API de solo lectura: `/api/comandantes`, `/api/filtros`, `/api/nombres` y `/api/parecidos`.

## Privacidad y seguridad

No hace falta cuenta, y no hay publicidad ni seguimiento. Sin cuenta, los favoritos y las preferencias se quedan en el navegador, y se puede elegir qué recuerda. Los textos completos: [privacidad](https://el-atlas-del-mana.vercel.app/privacidad), [cookies](https://el-atlas-del-mana.vercel.app/cookies) y [condiciones](https://el-atlas-del-mana.vercel.app/condiciones).

Para avisar de un fallo de seguridad, [SECURITY.md](SECURITY.md).

## Tecnología

Python, Django, Django REST framework y PostgreSQL. Datos e imágenes de [Scryfall](https://scryfall.com). Datos de torneos de [TopDeck.gg](https://topdeck.gg) y de combos de [Commander Spellbook](https://commanderspellbook.com).

## Ponerlo en marcha

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
export DEBUG=1
.venv/bin/python manage.py migrate
.venv/bin/python manage.py actualizar_cartas
.venv/bin/python manage.py runserver
```

En Windows (PowerShell):

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
$env:DEBUG="1"
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py actualizar_cartas
.venv\Scripts\python manage.py runserver
```

La web queda en `http://localhost:8000`. Ejemplo de la API: `/api/comandantes?colores=BG&mv=any&cantidad=1&estilo=any`

Más contexto para continuar el proyecto en [CLAUDE.md](CLAUDE.md).

## Aviso

Proyecto de aficionados no oficial, permitido por la Fan Content Policy. No aprobado ni respaldado por Wizards. Parte del material es propiedad de Wizards of the Coast. ©Wizards of the Coast LLC.

## Derechos

© 2026 Raúl Guirao Díaz. Todos los derechos reservados: el código se puede leer, pero no copiar, distribuir ni monetizar sin permiso. Detalles en [LICENSE](LICENSE). Lo de Wizards of the Coast y otros titulares es suyo.
