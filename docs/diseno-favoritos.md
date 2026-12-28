# Favoritos, «Parecidos a este» y «Porque te ha gustado»

Diseño aprobado por Raúl el 28-12-2026.

## Para qué
Guardar los comandantes que gustan y descubrir otros a partir de ellos, sin registrarse.

**No entra ahora:** inicio de sesión, pasar favoritos entre dispositivos, listas con nombre, popularidad.
**Sería un fallo:** que haga falta una cuenta, que el servidor guarde gustos o que salgan parecidos sin explicar por qué.

## Qué se ve

### Corazón
- En cada resultado (carta o pareja) y en la búsqueda por nombre. Vacío o relleno en granate; al marcar, un latido breve.
- Una pareja se guarda como una sola cosa, no como dos cartas.
- Sin JavaScript no aparece.

### Página `/favoritos`
Enlace «Favoritos» en la cabecera de todas las páginas, con el número guardado.

```
              Tus favoritos (5)
  Se guardan solo en este dispositivo. Si borras los
  datos del navegador, se pierden.

  [carta ♥]  [carta ♥]  [pareja ♥]  [carta ♥] ...

  ──────  Porque te ha gustado Krenko  ──────
  [Pashalik Mons]  [Ishi-Ishi]  [Tuktuk] ...
  Coincide en: Trasgo · Tokens · Tribal
```

- Orden: el último guardado, primero.
- Al quitar uno sale «Deshacer» unos segundos, en vez de preguntar antes.
- Vacía: explica el corazón y lleva al buscador y a «Ayúdame a elegir».
- «Porque te ha gustado»: una fila de 6 por cada uno de los 3 últimos favoritos. No repite cartas entre filas ni enseña las ya guardadas.

### «Parecidos a este»
- Botón en cada resultado y en cada favorito. Abre `/parecidos?carta=<id>` (o `<id>,<id>` si es pareja).
- Página normal, que se puede compartir y funciona sin JavaScript: arriba el comandante de partida; debajo, 12 parecidos con «Coincide en: …».
- Solo salen comandantes sueltos y no prohibidos; nunca el de partida.

## Cómo se decide el parecido
Se comparan los rasgos que ya tenemos. Cada rasgo compartido suma:

| Rasgo | Peso |
|---|---|
| Estilo de juego | 3 |
| Mecánica | 2 |
| Raza o clase | 2 si el de partida es Tribal; 0,5 si no |
| Habilidad | 1 |

- Lo raro vale más que lo común: compartir «proliferar» dice más que compartir «volar».
- Se divide entre todo lo que tienen los dos, para que no ganen las cartas con muchos rasgos.
- Si se sale de los colores de partida, baja al 70 %, pero puede salir.
- Una pareja suma los rasgos y colores de sus dos cartas.
- «Coincide en» enseña los 3 rasgos compartidos que más pesan.

Probado con los datos locales (3.734 comandantes, 17.977 rasgos; el cálculo tarda unos 15 ms, sin contar Neon):
- Krenko → Pashalik Mons, Ishi-Ishi, Tuktuk, General Kreat.
- Atraxa → la otra Atraxa, Ezuri, Tidus, Tekuthal. Con la raza siempre a 2 salían ángeles y horrores; por eso depende de Tribal.
- Yuriko → resultados flojos (0,33 como mucho): no tiene marcado que gana con daño de ninjas. Mejorará al corregir estilos.

## Enfoques considerados
**Dónde guardar**
1. **En el navegador, con nombre, imagen y enlace** (elegido). La página se ve al momento y el servidor no recibe la lista. A cambio, si Scryfall cambia una imagen se ve la antigua.
2. Solo los identificadores, pidiendo las cartas al servidor. Siempre al día, pero más lento y el servidor vería la lista entera.
3. Cuenta de usuario. Descartado por ahora.

**Dónde calcular**
1. **En el servidor, al pedirlo** (elegido). No cambia la base de datos y las reglas se ajustan sin reimportar.
2. Tabla calculada en cada actualización. Más rápida, pero añade migración y hay que recalcular con cada cambio de reglas. Se pasaría a esta si con Neon tarda más de medio segundo.

## Cómo se construye
- `parecidos.py`: las reglas. Función que recibe una o dos cartas y devuelve parecidos con sus coincidencias. Los rasgos se guardan en memoria una hora para no releerlos.
- `paginas.py`: `/favoritos` y `/parecidos`. `views.py`: `GET /api/parecidos?carta=&lang=`, para las filas de favoritos.
- `serializers.py` ya da `oracle_id`, que es la clave que se guarda.
- `static/comandantes/favoritos.js`: guardar, quitar, pintar corazones y filas. `css/favoritos.css`.
- Clave `atlas-favoritos` en `localStorage`: `{version: 1, lista: [{cartas: [{id, nombre, imagen, url}], fecha}]}`. Máximo 200; al llegar, avisa y no guarda más.
- Lo leído del navegador se trata como no fiable: se pinta como texto y solo valen imágenes y enlaces de Scryfall.
- Pie de página: añadir que los favoritos se guardan solo en el dispositivo.

**Errores**
- Identificador mal escrito o más de dos: 400. Carta que no existe: 404.
- Navegador sin almacenamiento: no se enseñan corazones; el resto funciona.
- Si falla una fila de «Porque te ha gustado», no se enseña esa fila.
- Mismo límite de peticiones que el resto.

## Pruebas (antes que el código)
- Reglas: estilo pesa más que habilidad; lo raro, más que lo común; raza según Tribal; colores al 70 %; parejas; sin prohibidas, trasfondos ni la propia carta.
- Páginas y API: contenido, 400, 404, límite de peticiones, enlaces en la cabecera.
- En el navegador: marcar, recargar, quitar, deshacer, pareja, datos estropeados, móvil y teclado.

## Orden de trabajo
1. `parecidos.py`, API y página «Parecidos a este».
2. Corazones y `/favoritos`.
3. «Porque te ha gustado».

Un solo PR, con un commit por paso.
