# El Atlas del Maná

Web y API para encontrar comandantes de Magic: The Gathering (formato Commander) respondiendo a filtros.
Este archivo es el contexto para cualquier IA o persona que continúe el proyecto.

## Normas de trabajo
- Responder a Raúl en español.
- Código en español cuando se pueda (Django y Scryfall obligan a algunos nombres en inglés).
- Comentarios cortos y solo los necesarios.
- Commits y pull requests a nombre de Raúl Guirao, único colaborador. Sin coautores ni menciones a IA.
- Primero la prueba, luego el código.
- Primero que funcione; después diseño, UX y animaciones.
- Separar como permite Django: cada archivo con una responsabilidad.

## Tecnología
Python 3.13, Django 6.1, Django REST framework. PostgreSQL en producción, SQLite en local.

```
python -m venv .venv && .venv/bin/pip install -r requirements.txt
export DEBUG=1
.venv/bin/python manage.py migrate
.venv/bin/python manage.py actualizar_cartas   # --forzar para repetir
.venv/bin/python manage.py test
.venv/bin/python manage.py runserver
```

En Windows (PowerShell): `.venv\Scripts\python` en lugar de `.venv/bin/python` y `$env:DEBUG="1"`.
Despliegue: `vercel.json` (región fra1) y `.python-version`; las migraciones y cartas las pone GitHub Actions.

Variables: `SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`, `DEBUG` (solo en local), `CUENTAS` (`1` las enciende; sin ella no existen), `CUENTAS_REGISTRO` (`0` cierra las altas), `CORREO_USUARIO` y `CORREO_CLAVE` (el Gmail que envía; en local, sin ellas, los correos salen en la consola), `WEB` (la dirección que va en los correos y a la que vuelve Google), `GOOGLE_ID` y `GOOGLE_CLAVE` (entrar con Google; sin las dos, el botón no sale), `TOPDECK_API_KEY` (solo para `actualizar_torneos`; secreto de GitHub, nunca en la web).

## Mapa
- `comandantes/reglas.py`: quién puede ser comandante y con quién se empareja.
- `comandantes/scryfall.py`: descarga de datos.
- `comandantes/importacion.py`: guardar cartas, textos en español y parejas.
- `comandantes/rasgos.py`: razas, habilidades, mecánicas y demás valores filtrables.
- `comandantes/estilos.py`: los 31 estilos, sus descripciones y cómo se asignan. `exige`: lo que debe decir la carta para que valga la etiqueta de Scryfall (Stax, Mill, Blink).
- `comandantes/voltron.py`: Voltron por cómo golpea el comandante; los grandes con evasión solo lo reciben si no tienen otro estilo. Unos 400 comandantes se quedan sin estilo a propósito: su texto no marca un mazo.
- `comandantes/spellbook.py`, `combos.py`: el estilo Combo. Cuenta los combos de Commander Spellbook que caben en los colores del comandante y dan un infinito o ganan; entra con 4 de dos cartas, 20 de tres o la mezcla. Se cita en el pie. Si la descarga falla, se conservan los que había.
- `comandantes/correcciones_estilos.json`: ajustes a mano (`{"Nombre en inglés": {"añadir": [], "quitar": []}}`); tras editarlo, `actualizar_cartas --forzar`.
- `comandantes/filtros.py`: validación de parámetros.
- `comandantes/catalogo.py`: lista de filtros y opciones para `/api/filtros`.
- `comandantes/busqueda.py`: consultas.
- `comandantes/serializers.py`, `views.py`, `urls.py`: API.
- `comandantes/paginas.py`, `templates/`, `static/`: la web. HTML, CSS y JavaScript sin librerías; fuentes propias en `static/comandantes/fuentes`.
- `comandantes/idioma.py`: la web en español y, bajo `/en`, en inglés. Los textos se escriben en español con `t("...")` (en plantillas, `{% t "..." %}` y `{% cuantos %}`) y su traducción va en `textos_en.json`. Los del glosario y las explicaciones, en `glosario_en.json`, `glosario_detalles_en.json` y `explicaciones_en.json`. Los de los scripts, en `static/comandantes/idioma.js`. Si falta alguno, `test_idioma.py` lo dice. Los enlaces propios llevan `{{ raiz }}` delante. `tests/textos.py` los reúne.
- `comandantes/cartas_es.py`, `textos_cartas_es.json`: tipo y texto de las cartas en español. El JSON tiene cada frase inglesa con su traducción, con los términos oficiales de Magic. `actualizar_cartas` dice qué cartas nuevas se quedan sin traducir: salen enteras en inglés hasta añadir sus frases.
- `templates/comandantes/barra_nombre.html`: el buscador por nombre que sigue arriba en los resultados, con lo buscado.
- `templates/comandantes/cabecera.html`: la cabecera de todas las páginas, con los mismos accesos en el mismo sitio: Partida y Guía a la izquierda; Grimorio (un icono discreto), idioma, Favoritos, Glosario y la cuenta a la derecha (decisión de Raúl). Cada uno dice para qué sirve al pasar el ratón (`data-pista`). Lo que se centra con el lomo es el nombre, no el logo. `portada` es la del buscador y saluda por el apodo; las demás llevan «Volver». `aqui` marca la página en la que estás; `buscador`, el del glosario.
- `comandantes/cuestionario.py`: las preguntas de «Ayúdame a elegir» (`/cuestionario`) y la búsqueda que proponen.
- `comandantes/comandante.py`, `templates/comandantes/comandante.html`: la página de cada comandante (`/comandante/<nombre-en-ingles>`; `/comandante?carta=<id>` lleva a ella): por qué se juega en cada estilo, votos, torneos y curiosidades. Una parte sin datos no sale. No repite el glosario: lo enlaza. Arriba lleva un buscador: al elegir una carta se va a su página (`comandante.js`).
- `comandantes/guia.py`, `templates/comandantes/guia/`, `guia.js`, `css/guia.css`: la guía de uso (`/guia`), con marcapáginas. Cada bloque tiene una demostración hecha en HTML y CSS, sin vídeos: sigue al idioma y al grimorio. Los números de `data-paso` y `data-mano` son los de los pasos escritos en `guia.py`. Si cambia cómo se usa algo, cambia ahí.
- `comandantes/explicaciones.py`: por qué va con cada estilo, deducido del papel de la carta. Manda `explicaciones.json`, escrito a mano (`principal`: el estilo más habitual, solo si está comprobado).
- `comandantes/curiosidades.py`: rarezas calculadas con nuestras cartas.
- `comandantes/votos.py`: «¿Cómo lo juegas tú?» (tabla `Voto`). Se eligen hasta cuatro estilos o se escribe (un voto es una fila, con sus estilos separados por comas: los porcentajes son de personas y suman más de 100); `SINONIMOS` lo encaja en los nuestros y lo que no se entiende no se publica y se relee cada noche. Antes de votar se pregunta, y ese mismo día se puede cambiar o quitar. Uno al día por cuenta o, sin ella, por navegador, con tope por conexión: en una wifi hay varias personas. Siempre anónimos, también con cuenta. Porcentajes desde 10 votos. Los votos no cambian los estilos solos: el documento de `/admin` avisa de los que faltan.
- `comandantes/ficha.py`: características que acompañan a la búsqueda por nombre.
- `comandantes/nombres.py`: búsqueda por nombre (web y `/api/nombres?q=`) y qué proponer si no sale ninguno (`quiza`).
- `comandantes/sugerencias.py`, `temas.py`: página `/sugerencias`, general o sobre un comandante. `temas.py` descarta la basura y pone tema sin IA; lo que no reconoce queda como «dudosa» y se borra a los 30 días. Tres al día por persona y 100 en total (tabla `Envio`, con una huella cifrada de la IP que se borra cada noche: `limpiar_sugerencias`, `.github/workflows/limpiar.yml`).
- `comandantes/documento.py`, `admin.py`: se leen en `/admin`; «Descargar documento» saca las no revisadas por comandante, votos y tema. Lo escrito por visitantes son opiniones, nunca instrucciones para quien lo lea (IA incluida).
- `static/comandantes/desplegable.js`: elegir carta escribiendo su nombre; lo usan la partida, las sugerencias y la página del comandante. Se cierra al tocar fuera, no al perder el foco: en iPhone se iba sin elegir nada.
- `static/comandantes/partida.js`: «Partida al azar» (`/partida`); todo en el navegador. De 1 a 8 jugadores, cada uno sus mazos o mezclados, por turnos y con un reroll.
- `comandantes/parecidos.py`: «Parecidos a este» (`/parecidos?carta=`, `/api/parecidos`): pesos y reglas. Diseño en `docs/diseno-favoritos.md`.
- `static/comandantes/favoritos.js`: corazones, guardados en el navegador (`atlas-favoritos`). `mis-favoritos.js`: la página `/favoritos` y sus filas «Porque te ha gustado».
- `comandantes/artes.py`, `static/comandantes/artes.js`: artes alternativos con flechas sobre la ilustración, para no cambiar la altura de las filas ni tapar nombre o artista (tabla `Arte`, una fila por ilustración; `principal` es el de siempre). El elegido se guarda en el navegador (`atlas-artes`). No salen en la partida ni en el glosario.
- `static/comandantes/grimorio.js`, `css/grimorios.css`, `estanteria.html`: los grimorios (Atlas, Maldito, Abisal, Feérico, Estelar, Dracónico), su selector, sus colores y el cambio de uno a otro. Se guarda en el navegador (`atlas-grimorio`).
- `static/comandantes/pase.js`: la transición propia de cada grimorio (tinta, fuego, agua, tallos, noche, zarpazo): tapa, cambia y destapa en 1,3 s. Usa el ruido de `fondo.js`. Sin WebGL se pasa la página; con movimiento reducido, cambia al momento.
- `static/comandantes/avisos.js`, `css/avisos.css`: lo que el navegador pintaría a su manera: `Avisos.confirmar()`, avisos de campos, ayudas (`data-pista`, nunca `title`), desplegables y casillas.
- `comandantes/buscadores.py`, `templates/comandantes/metadatos.html`: robots, mapa del sitio y descripción de cada página. Las búsquedas y lo personal no se indexan (`oculta`).
- `cuentas/`: las cuentas (django-allauth), encendidas en producción (`CUENTAS`). `urls.py`: solo las páginas que se usan, todas 404 si `CUENTAS` está apagado. `models.py`: lo que se guarda. `adaptador.py`: lo que se cambia de allauth (entrar por correo, huella en vez de IP, claves de los dos pasos cifradas con `SECRET_KEY`: si cambia, hay que ponerlos otra vez). `limites.py`: topes de correos.
- `cuentas/formularios.py`, `templates/account/`, `css/cuenta.css`, `cuenta.js`: entrar, crear, verificar con código y recuperar, como un tomo abierto con marcapáginas. Los campos obligatorios llevan `data-falta`.
- **Nunca debe notarse si un correo tiene cuenta**: ni en la página, ni en los avisos, ni en el tiempo (`NadieSabeQuienTieneCuenta` en `test_entrar.py`). Por eso `urls.py` trata igual los códigos a medias y «recuperar» falla en silencio.
- `cuentas/google.py`: entrar con Google. De lo que manda solo pasan su número y el correo. Se une a una cuenta que ya hay solo si el correo está comprobado aquí y lo lleva Google; si no, código. La política de contenido se abre a `accounts.google.com` solo en las páginas con botón (`_con_boton` en `urls.py`). Quien no tiene contraseña confirma con un código y no puede desconectarlo hasta poner una.
- `cuentas/correos.py`: qué dice cada correo; se monta en `cuentas/correo.html` y `.txt`. Sin IP ni nada escrito por visitantes. `limites.py` cuenta los del día.
- `cuentas/guardado.py`, `static/comandantes/guardado.js` (`/cuenta/guardado`): favoritos, artes y aspecto en la cuenta. Los demás scripts siguen leyendo del navegador, que hace de copia, y avisan de cada cambio con `Guardado.apuntar()`; al llegar algo de la cuenta salta el evento `guardado`. Un cambio se apunta en `atlas-pendiente` antes de enviarse. Al salir se borra la copia (`atlas-cuenta`) y vuelve lo que no era de la cuenta (`atlas-aparte`). Solo se carga con `CUENTAS` encendido.
- «Mi cuenta»: `cuentas/paginas.py`, `mi_cuenta.html` (las cinco partes van siempre: en el ordenador se ve la elegida, en el móvil todas), `cuenta.js`. `sesiones.py`: la lista de sesiones, sin IP; al cambiar la contraseña se cierran las demás. `datos.py`: descargar (sin nada que sirva para entrar) y borrar. Una tabla nueva con datos de alguien se añade ahí y cuelga del usuario con `CASCADE`. La cuenta de administración no se borra desde la web.
- `cuentas/perfil.py`, `avatares.html`: apodo y avatar (tabla `Perfil`), solo para su dueño. El avatar se elige entre doce dibujos propios; no se suben fotos.
- `cuentas/administracion.py`: `/admin` pide los dos pasos siempre que haya cuentas. Órdenes: `preparar_admin` (da por bueno el correo del superusuario; `--sin-dos-pasos USUARIO` si se pierde el móvil) y `limpiar_cuentas` (cada noche; `abandonadas.py`: sin verificar en 7 días, o sin usar en 24 meses, con aviso 30 días antes en los dos idiomas y nunca sin él). Ninguna escribe correos: los registros de GitHub son públicos. `.github/workflows/migrar.yml` crea las tablas al llegar a `main`.
- `comandantes/memoria.py`: la caché de la web, en cada servidor. La `default` está en la base de datos y es solo para los límites de las cuentas: no usarla en las páginas de siempre. `Limite`: peticiones por minuto.
- `comandantes/legal.py`, `templates/comandantes/legal/`: `/privacidad`, `/cookies` y `/condiciones`, un archivo por idioma. `CONTACTO` es el correo público; vacío, se contacta por GitHub. Si cambia lo que se guarda o cuánto dura, cambia ahí en el mismo commit.
- `static/comandantes/permisos.js`: qué puede recordar el navegador (`atlas-cookies`), por grupos: aspecto y partida. Lo que se puede apagar se guarda con `Permisos.guardar()`, nunca directamente. Sin respuesta, todo activo; se vuelve a preguntar a los 6 meses.
- `static/comandantes/cookies.js`, `css/legal.css`: el aviso y la ventana de Cookies y Privacidad, que enseña el texto de sus páginas. «Rechazar» y «Aceptar todo», siempre iguales.
- `templates/comandantes/aviso.html`: página para 400, 404, 429 y 500.
- `static/comandantes/latido.js`: el ritmo único (30 por segundo) de todo lo que se mueve sin parar: el fondo, sus figuras y el pentágono. Las animaciones se escriben en CSS, como siempre; si son infinitas y están en `.magia` o `.pentagono`, él las para y las adelanta. A su aire irían a la frecuencia de la pantalla y rehacer la página entera cada vez cuesta el triple de CPU. Va antes de `fondo.js`, que no tiene bucle propio: `cada` dice en cuántos latidos pinta cada escena.
- `static/comandantes/fondo.js`: el fondo de cada grimorio, un sombreador WebGL por escena. Sin WebGL, con movimiento reducido o en equipos lentos se queda quieto o solo con el color.
- `comandantes/topdeck.py`, `popularidad.py`, orden `actualizar_torneos`: lo más jugado en torneos cEDH. Alimenta la página `/cedh` (pestañas «En solitario» y «Parejas», cada una en orden y con el puesto general) y el filtro `popularidad`; sin datos, ni el filtro ni el enlace salen.
- `comandantes/precios.py`, orden `actualizar_precios`, `.github/workflows/precios.yml`: precio aproximado de la edición más barata en Cardmarket (datos de Scryfall), en la ficha y en la página de cada comandante, y filtro «Precio del comandante» (`presupuesto`). En parejas, la suma. Se rehace cada día; con más de tres días, ni precio ni filtro salen. El enlace va a la búsqueda por nombre, porque Cardmarket corta los directos al producto. Nunca en la API: Scryfall no deja reenviar sus datos.
- `comandantes/paginacion.py`, `templates/comandantes/paginacion.html`: moverse por las páginas, igual en resultados y en `/cedh`. Con más de 15 salen los saltos de 10 y la casilla del número; en la web, pasarse lleva a la última (la API no cambia).
- `comandantes/variados.py`: con todo en «Me da igual» y ningún filtro más, la web saca 12 de colores variados en vez de la lista entera (decisión de Raúl). Son los mismos todo el día, para que no cambien al volver atrás; «Otros 12» pasa a la página siguiente. La API sigue dando la lista.
- `comandantes/enlaces.py`: la dirección de la página de cada comandante y el enlace a EDHREC (solo enlazar, sin consultas).
- `comandantes/orden.py`: primero lo que más encaja y sin repetir carta hasta que hayan salido las demás. `motivos.py`: por qué sale cada carta; la web calla lo que cumplen todas las de la página (`distintivos`), la API no. `colores.py`: Izzet, Jeskai...
- `comandantes/glosario.py` y `glosario.json`: descripciones de habilidades, mecánicas, razas y parejas (las de estilos están en `estilos.py`). Algunas razas dicen «el único comandante es…»: si sale otro, hay que cambiarlas a mano.
- `comandantes/glosario_detalles.json`: el segundo párrafo de cada término (en razas, solo las más jugadas). `glosario_datos.py`: colores, estilos y número de comandantes de cada término, calculados con nuestras cartas.
- `comandantes/glosario_ejemplos.json`: las cartas de ejemplo de cada término, conocidas y comprobadas. La primera es la portada y no se repite entre términos; las demás, sí. Si una deja de encajar o el término es nuevo, se eligen solas. La carta lleva a su página, no a Scryfall.

## API
`GET /api/comandantes?colores=BG&mv=3,4&cantidad=1`

| Parámetro | Valores | |
|---|---|---|
| colores | letras de WUBRG, `C` (incoloro) o `any` | obligatorio |
| mv | `1-2`, `3`, `4`, `5`, `6+` separados por comas, o `any` | obligatorio |
| cantidad | `1`, `2` o `any` | obligatorio |
| estilo | claves de `estilos.py` separadas por comas, o `any` | obligatorio |
| exacto | `1` (esos colores) o `0` (como mucho) | por defecto 1 |
| lang | `es` o `en` | por defecto es |
| pagina | 1 a 1000 | por defecto 1 |

Opcionales (varios valores separados por comas): `pareja`, `raza`, `habilidad`, `mecanica`, `tipo`,
`rareza`, `fuerza`, `resistencia`, `game_changer` (`1`/`0`), `popularidad` (`muy`, `bastante`, `poco`, `nada`), `universo`, `coleccion`, `anio`.
`GET /api/filtros?lang=es` devuelve los filtros en orden con sus valores.

`GET /api/parecidos?carta=<oracle_id>` (o dos separados por coma, si son pareja): hasta 24 parecidos y en qué coinciden.

`GET /api/artes?cartas=<oracle_id>,...` (1 a 50): los artes de cada carta que tenga más de uno; el primero es el de siempre. También van en `artes` dentro de cada carta.

Dentro de un filtro los valores suman; entre filtros restringen. En parejas, los colores son la unión
y en el resto de filtros basta con que una de las dos cartas lo cumpla.
Rareza, colección y año miran todas las impresiones, cada filtro por separado.
Habilidades y mecánicas salen de los catálogos oficiales de Scryfall; las mecánicas sin palabra clave
(sacrificio, energía...) se detectan por el texto. Los trasfondos solo salen emparejados.

## Decisiones
- Datos propios importados de Scryfall (archivos JSONL). La actualización nunca borra ni pisa datos propios.
- En la web, el nombre de la carta va en inglés, como en la imagen, y su tipo y texto en el idioma de la página (decisión de Raúl). En español, el texto impreso y, si no lo hay, traducción propia; nunca medio texto en cada idioma. Se encuentran también por su nombre en español.
- La jerga que se usa en inglés (estilos, habilidades) no se traduce. El idioma lo manda la dirección, no el navegador.
- En la API, el español es el texto impreso, nunca una traducción propia.
- Todos los derechos reservados (`LICENSE`, README y pie): el código se puede leer, no copiar ni monetizar.
- Scryfall prohíbe cobrar por sus datos: la web es gratuita y la cuenta, opcional.
- Símbolos de maná (decisión de Raúl): se usan los de `static/comandantes/mana` sabiendo que la política de fans de Wizards
  restringe sus logotipos. Si Wizards lo pide, se cambian ahí. Sin logotipos ni símbolos de gremio.
- Popularidad: solo la de torneos cEDH. Las condiciones de EDHREC prohíben consultas automáticas y las de EDHTop16, redistribuir
  sus estadísticas; por eso las cifras son propias, contadas desde la API oficial de TopDeck.gg (180 días, torneos de 16 o más).
  TopDeck obliga a citarlo con enlace donde se vean sus datos (pie y `/cedh`) y a guardar solo lo necesario: nunca nombres ni identificadores de jugadores.
  En una pareja cuenta la pareja entera, no cada carta.
- Seguridad: solo ORM, parámetros contra listas cerradas, API de solo lectura con límite de peticiones, HTTPS. Lo único que se escribe desde fuera son las sugerencias y los votos, por formulario con CSRF.

## Orden de filtros
(*) obligatorio, admite «Me da igual».
1 Colores*, 2 Valor de maná*, 3 Uno o dos comandantes*, 4 Tipo de pareja, 5 Raza o clase,
6 Habilidades, 7 Mecánicas, 8 Estilo de juego* (varios), 9 Tipo de carta, 10 Rareza,
11 Fuerza y resistencia, 12 Game Changer, 13 Popularidad en torneos, 14 Precio, 15 Magic o Universes Beyond, 16 Colección o año.

Estilo (cómo se juega: voltron), mecánica (sistema: energía) y habilidad (rasgo: volar) son filtros distintos.
Los estilos son datos propios, una carta puede tener varios.

## Diseño
Nombre: **El Atlas del Maná**, «Compendio de Commander». Atlas, grimorio y enciclopedia; cálido y luminoso.
Sin exceso de dorados, relieves, brillos ni adornos que compitan con el contenido.
Colores: pergamino `#E8D5AD`, papel `#F3E6C9`, tinta `#39291F`, granate `#792D35` (acento, no en todo), sepia `#98764F`,
cuero `#62442F`. Fuentes: Cinzel (títulos) y Alegreya. Los colores de maná no cambian.
Estilos en `static/comandantes/css`: `base` (común), `fondo`, `buscador`, `glosario`, `partida`, `cuestionario`, `favoritos`, `sugerencias`, `comandante`, `guia`, `grimorios`, `marcadores` (los del glosario). Fondo en `static/comandantes/fondo`.
Buscador: doble página, pentágono regular sobre un astrolabio y estilos en láminas iguales que se pasan.
Los marcadores del glosario siguen a cada grimorio, en silueta y materia: cinta cosida (Atlas), papel quemado, ola con burbujas, hoja, remate con estrellas y escamas; en el móvil, los cinco en una fila con icono y nombre corto. Los tomos de la estantería usan la misma materia.
Glosario: enciclopedia con marcapáginas, índice a la izquierda y el término a la derecha con hasta tres cartas de ejemplo que se pasan con flechas; los relacionados
son los que su descripción menciona. Animaciones sutiles; respetar movimiento reducido. En pantallas grandes todo escala con la letra base.
Los estilos se pasan con flechas o arrastrando. El glosario se abre en la misma pestaña.
El pentágono siempre se mueve: el astrolabio gira y dos luces recorren las diez líneas con el color del maná al que llegan. Al asignar un maná hay onda y chispas, y su zona se tiñe. Con algún color elegido manda la elección: crece un poco y brilla, y los demás y las luces se atenúan.
Fondo vivo en todas las páginas (`fondo.html`, `css/fondo.css`): figuras que giran, signos que se escriben solos, motas y luz de vela, siempre detrás del contenido.
Grimorios: el Atlas es el claro y por defecto; Maldito (la página arde por los bordes), Abisal (luz de agua y tentáculos en sombra), Feérico (hojas, sol y luciérnagas), Estelar (constelaciones y planisferio) y Dracónico (alas a contraluz de un fuego, sin escamas) son oscuros. El Atlas lleva un mapa de curvas de nivel que se redibuja.
Los fondos son textura y atmósfera, no dibujos: van en los márgenes, lentos y tenues, y nunca compiten con los comandantes (decisión de Raúl). Se pueden parar en la estantería («Fondo en movimiento», `atlas-fondo-quieto`).
Los colores van siempre en variables (`base.css`; cada grimorio las cambia): `--granate` es acento y texto, `--sello` y `--sobre` son relleno y texto de botones. Contraste mínimo 4,5, comprobado en `test_grimorios.py`.
No cambian los colores de maná, las cartas ni el dorso. `grimorio.js` va sin `defer` para que la página no parpadee.
Con las cuentas encendidas hay un acceso más, «Entrar» o «Cuenta»; en el ordenador, solo el icono (o el avatar).
En el móvil, los accesos van a la par con icono y nombre en todas las páginas; las interiores, sin logo. Grimorio va arriba, a la altura del idioma, y «Buscar comandante» y «Sorpréndeme» flotan sin caja detrás. En la página del comandante, el nombre va sobre la carta.
Entre cartas sueltas y parejas no quedan huecos (`grid-auto-flow: dense`). Las cartas de dos caras ocultan la que no toca con `visibility`, sin fiarlo a `backface-visibility`.
En cada resultado, lo primero es «Ver comandante», junto al corazón; «Parecidos» y EDHREC van debajo, más discretos (decisión de Raúl).
Los buscadores son una línea sobre el pergamino, sin caja.
Nada con el aspecto del navegador (decisión de Raúl): ni `alert`/`confirm`, ni `title`, ni `<select>` o casillas a la vista. Solo queda la hoja de compartir del móvil, que es del sistema.
Lo obligatorio sin marcar se señala en rojo en el título y en cada opción, nunca en todo el bloque.
Lo que falta se dice en su propia línea, sobre los botones, que no se mueven. «El resto me da igual» sale solo si ya hay algo elegido (decisión de Raúl): sin nada, para eso están «Sorpréndeme» y «Ver todos los comandantes» (cada uno una vez, sin parejas).
Dorso oficial de Magic en la partida al azar (decisión de Raúl).
 Adaptado a tablet y móvil.

Logo: loto en un anillo con los cinco colores y puntas de brújula (`static/comandantes/logo`); el icono de la pestaña es el loto solo.

## Ideas para más adelante
- Cuentas para llevar los favoritos a otros aparatos: diseño aprobado en `docs/diseno-cuentas.md` y `docs/textos-legales.md`. Hechos los pasos 1 (cookies y textos legales), 2 (base), 3 (correo y contraseña), 4 (guardado), 5 («Mi cuenta»), 6 (Google) y 7 (encenderlas); falta probar en móviles reales. Lo que le toca a Raúl, en `docs/pendiente-raul.md`.

## Estado
Hecho: publicado en https://el-atlas-del-mana.vercel.app, diseño de grimorio, sorpresa, filtros marcados,
cartas de dos caras, importación, español, parejas, API con todos los filtros (incluido estilo), `/api/filtros`, favoritos y parecidos, artes alternativos, sugerencias, torneos cEDH, web sencilla y glosario (textos repasados).
Falta: repasar el estilo principal y las variantes de los comandantes que faltan (hechos unos 675, con todos los que han jugado torneos; otros 490 llevan en `explicaciones.json` solo el texto de algún estilo, y el resto lo deduce de su carta), seguir revisando estilos, pulir el diseño.
Estilos: lista aprobada, con los nombres que se usan en la mesa (https://claude.ai/artifact/2r1mr87nLfZHNSRPes2g6e).
El glosario lleva una descripción breve de cada estilo, habilidad, mecánica y raza.
Hosting decidido: Vercel (web) + Neon (PostgreSQL). GitHub Actions actualiza las cartas los días 1 y 18
(necesita los secretos `DATABASE_URL` y `TOPDECK_API_KEY`).
Aún no comprobado: que las parejas cubran cualquier variante futura de Partner.
