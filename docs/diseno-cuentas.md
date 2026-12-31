# Cuentas: entrar, registrarse y llevarse los favoritos

Aprobado por Raúl el 31-12-2026. Bocetos ya vistos: https://claude.ai/artifact/2pT26HgMJwWFv2nWrNTo82 (privado).
Los textos para el público están en [textos-legales.md](textos-legales.md).

## Para qué
Quien quiera, entra y encuentra sus favoritos, sus artes y su grimorio en todos sus dispositivos. Quien no, sigue como hasta ahora: todo en su navegador.

**Entra:** correo y contraseña, Google, verificar el correo, recuperar la contraseña, cambiar correo y contraseña, sesiones, descargar y borrar los datos, aviso de cookies, privacidad y condiciones.
**No entra:** apodos, perfiles públicos, listas compartidas, boletines, otras redes para entrar, aplicaciones.
**Sería un fallo:** que algo exija cuenta, que alguien pierda favoritos, que se pueda saber quién tiene cuenta, o guardar un dato que no se usa.
**Condiciones:** no cuesta dinero, y nada de lo que hoy funciona cambia para quien no entra.

## Qué se ve
Como en los bocetos. Lo que conviene no olvidar:

- **Ordenador:** libro como el del glosario, hasta abajo. Marcapáginas: Entrar, Crear cuenta y Recuperar contraseña; ya dentro, Guardado, Cómo entras, Sesiones y Tus datos.
- **Móvil:** solo el formulario. En la cabecera, un quinto acceso: «Entrar» o «Cuenta».
- **Cookies y privacidad:** ventanas con dos marcapáginas. Además, `/privacidad`, `/cookies` y `/condiciones` son páginas normales con el mismo texto, para enlazarlas y para quien no tiene JavaScript.
- Todo en español e inglés, en los seis grimorios y con teclado.

**Añadido a los bocetos:** en «Entrar» y «Crear cuenta», una casilla sin marcar: «Mantener la sesión abierta en este dispositivo». Vale también para Google. La guía de la AEPD solo libra del permiso a la cookie de sesión que se borra al cerrar el navegador, salvo que la persona pida que dure.

| Dirección | Qué es |
|---|---|
| `/cuenta/entrar`, `/cuenta/crear`, `/cuenta/verificar` | Entrar y registrarse |
| `/cuenta/recuperar`, `/cuenta/nueva/<clave>` | Contraseña olvidada |
| `/cuenta`, `/cuenta/acceso`, `/cuenta/sesiones`, `/cuenta/datos` | Mi cuenta |
| `/cuenta/google`, `/cuenta/google/vuelta`, `/cuenta/google/crear`, `/cuenta/google/quitar` | Entrar o conectar, volver, aceptar las condiciones la primera vez y desconectar |
| `/cuenta/confirmar/codigo`, `/cuenta/contrasena/poner` | Para quien entra solo con Google |
| `/cuenta/correo`, `/cuenta/contrasena`, `/cuenta/borrar` | Cambiar y borrar. Antes de tocar nada piden la contraseña |
| `/cuenta/salir`, `/cuenta/descargar`, `/cuenta/sesiones/cerrar`, `/cuenta/artes/quitar` | Solo por POST |
| `/privacidad`, `/cookies`, `/condiciones` | Textos legales |

En inglés, las mismas bajo `/en`.

## Enfoques considerados
1. **django-allauth** (elegido por Raúl). Gratis, mantenido, compatible con Django 6.1. Trae verificación por código, Google, límites y avisos. A cambio, hay que ajustar bien sus opciones y vestir sus páginas.
2. A mano con Django. Menos dependencias, pero la seguridad de Google y de los códigos sería nuestra.
3. Un servicio externo. Rápido, pero los correos vivirían en otra empresa y podría acabar siendo de pago.

## Qué se guarda
Aplicación nueva, `cuentas/`, separada de `comandantes/`. Se usa el usuario de Django que ya existe en `/admin`.

| Tabla | Campos | Notas |
|---|---|---|
| Usuario (Django) | correo, contraseña cifrada, alta, última entrada | Nombre de usuario interno al azar. Nombre y apellidos, vacíos |
| `Favorito` | usuario, carta, segunda carta (si es pareja), fecha | Único por usuario. Máximo 200 |
| `ArteElegido` | usuario, carta, id de la ilustración | El id y no la fila: `Arte` se rehace. Máximo 500 |
| `Preferencias` | usuario, grimorio, fondo quieto, último uso, cuándo cambió la contraseña, cuándo se avisó del borrado | |
| `Aceptacion` | usuario, versión de las condiciones, fecha | Prueba de que aceptó |
| `Sesion` | usuario, sesión, navegador («Chrome en Windows»), fechas | Sin IP. La de allauth (`usersessions`) la guarda, por eso no se usa |
| `CorreosDelDia` | día, tipo, cantidad | Solo el número, para el tope |

- De Google solo se guarda su número de cuenta y el correo. Se pide `openid email`, no el perfil; nombre, foto y claves de acceso se descartan.
- **Se quedan en el dispositivo:** la mesa de la partida y qué ha votado. Los votos y las sugerencias siguen siendo anónimos: nunca se unen a la cuenta.

## Pasar datos entre el navegador y la cuenta
- **Al entrar:** los favoritos del navegador se suman a los de la cuenta, sin repetir. En artes y grimorio manda la cuenta; si no tiene, se usan los del navegador. Si se pasa de 200, entran los más recientes, se avisa y los demás no se borran del navegador.
- **La primera vez** se enseña cuánto se ha sumado, con «No son míos», por si el ordenador es compartido: lo deshace. Lo que no entra en la cuenta espera en `atlas-aparte` y vuelve a ese navegador al cerrar la sesión.
- **Con la sesión abierta:** cada cambio se envía al momento («añade» o «quita», no la lista entera), así dos dispositivos no se pisan. Al abrir una página se leen los datos si han pasado más de 5 minutos.
- **Sin conexión:** el cambio se ve y espera en `atlas-pendiente`, ligado a esa cuenta. Se envía al volver.
- **Al cerrar sesión, o si caduca:** se borra la copia de ese navegador y Favoritos dice «Entra para ver tus favoritos», para que nadie crea que los ha perdido. `atlas-cuenta` recuerda que esa copia era de una cuenta. Lo pendiente de enviar espera a que vuelva a entrar la misma cuenta.
- **Al borrar la cuenta:** se puede dejar una copia de los favoritos en el dispositivo.

Peticiones: `GET /cuenta/guardado` y `POST /cuenta/guardado` (un cambio o la suma inicial). Van con sesión y CSRF, fuera de `/api`, que sigue siendo pública y de solo lectura. El servidor solo acepta identificadores de cartas e ilustraciones que existen: nombres, imágenes y enlaces salen de nuestras tablas, nunca del navegador.

## Seguridad

### Contraseñas
- Argon2id, con PBKDF2 detrás para las que ya existen (la de `/admin` se actualiza sola al entrar).
- De 10 a 128 caracteres. Sin obligar a símbolos. No valen las comunes, las que son solo números ni las que se parecen al correo.
- Cambiar contraseña, correo o Google, descargar los datos y borrar la cuenta piden confirmar quién eres si han pasado más de 5 minutos. Quien solo usa Google confirma con un código por correo.

### Correo, códigos y enlaces
- Código de seis cifras: 15 minutos, 3 intentos, un solo uso. Sin verificar no se entra, y a los 7 días se borra.
- Enlace de recuperación: una hora, un solo uso. Al cambiar la contraseña se cierran las demás sesiones.
- Los enlaces usan siempre la dirección de la web fijada en la configuración, no la que diga la petición.
- La web responde lo mismo exista o no la cuenta, y tarda lo mismo. Si ya existía, su dueño recibe «Ya tenías una cuenta». Si se pide recuperar un correo desconocido, no se envía nada: así nadie usa la web para molestar a otros.
- Aviso por correo al cambiar contraseña o correo, conectar o quitar Google, y borrar la cuenta. Sin IP. Si cambia el correo, el aviso llega también al antiguo.

### Google
- Por redirección, sin cargar nada suyo en nuestras páginas, y con PKCE.
- Se une a una cuenta que ya existe solo si el correo está verificado en Google y aquí, y además lo lleva Google (Gmail o una empresa en Google Workspace). Google avisa de que un correo de otro servicio pudo cambiar de dueño después de comprobarlo: en ese caso, la cuenta nueva pide código, y una que ya existe se conecta desde «Mi cuenta».
- Una cuenta sin verificar con ese correo se borra al crear la de Google: si la hizo otra persona, su contraseña no puede servir después. La de administración, nunca.
- La dirección de vuelta sale de `WEB`, no de la petición. Hay dos, en español y en inglés, y las dos se apuntan en Google.
- No se puede quitar Google si no hay contraseña puesta.

### Límites
| Acción | Por conexión | Por correo o cuenta |
|---|---|---|
| Crear cuenta | 5 por hora | – |
| Entrar mal | 10 por minuto | 5 cada 5 minutos |
| Pedir recuperación | 5 por hora | 3 por hora |
| Pedir otro código | – | 1 por minuto, 5 al día |
| Guardar cambios | – | 60 por minuto |

- Tope de 100 correos al día en total, con 30 reservados para recuperar contraseñas y avisos. Al llegar, la web pide probar mañana.
- La conexión se lee como ya hace `sugerencias.py` (la primera IP que escribe Vercel). allauth no se fía de esa cabecera si no se le indica: sin este ajuste, los límites no valdrían.
- Los límites necesitan una memoria común a todos los servidores. La actual es de cada proceso y en Vercel no sirve. Se pone una **caché en la base de datos** como principal, con 10.000 entradas (de serie son 300 y borraría límites vivos). Lo que ya usa caché (`comandante.py`, `parecidos.py`, `curiosidades.py`, `votos.py` y el límite de la API) pasa a otra llamada `memoria`, para no ir más lento.
- Campo trampa contra bots, como en las sugerencias. Captcha solo si hay abuso.
- `CUENTAS_REGISTRO=0` cierra las altas sin tocar el código.

### Navegador
- Cookies de sesión y CSRF: `Secure` y `SameSite=Lax`. La de sesión, además, `HttpOnly`: ningún script puede leerla. Dura lo que el navegador, o 14 días con la casilla marcada.
- La política de contenido no se relaja. Solo en las páginas con botón de Google se añade `https://accounts.google.com` a `form-action`.
- Páginas de la cuenta: `Cache-Control: no-store`, fuera de buscadores, y sin enviar la dirección a otras webs (`Referrer-Policy: same-origin`), porque la de recuperar lleva una clave.
- Todo lo escrito por la gente se pinta como texto. Las consultas, siempre por el ORM.

### Administración
- `/admin` pide **verificación en dos pasos** y es obligatoria: sin configurarla no se pasa.
- En `/admin` se ve el correo y las fechas; nunca la contraseña, los códigos ni los favoritos.

### Datos y claves
- Neon declara cifrado AES-256 en el disco y conexión cifrada obligatoria. No se añade otra capa para el correo: la clave estaría en el mismo servidor y no protegería más.
- Claves nuevas, solo en Vercel, marcadas como sensibles y solo en producción: `CORREO_USUARIO`, `CORREO_CLAVE`, `GOOGLE_ID`, `GOOGLE_CLAVE`. Nunca en el repositorio ni en las vistas previas.
- Los errores se registran sin correos, códigos ni contraseñas.
- Las pruebas revisan que las dependencias no tengan fallos conocidos (`pip-audit`).

## Correo
Con la cuenta de Gmail del proyecto, por `smtp.gmail.com`. El nombre visible es «El Atlas del Maná».

- Google anula las contraseñas de aplicación al cambiar la de la cuenta: primero se cambia la contraseña y después se crean.
- Gmail corta el envío alrededor de 500 al día; el tope de 100 deja margen a los otros proyectos.
- Lo enviado por Gmail se queda en «Enviados», con la dirección de cada persona. Hay que vaciarlo cada mes: es lo que promete la privacidad.
- Si Gmail falla, la web lo dice y permite reintentar; la cuenta no se pierde.
- Cambiar de servicio es cambiar cuatro variables.

## Cookies y preferencias
La guía de la AEPD (mayo de 2024, apartado 2.1.2 b) libra del permiso a las preferencias que elige la propia persona, como el aspecto. Las nuestras lo son. El aviso con aceptar, rechazar y elegir es decisión de Raúl: da más control del que exige la guía.

| Grupo | Qué | Se puede apagar |
|---|---|---|
| Necesarias | `sessionid`, `csrftoken`, `atlas-favoritos`, `atlas-votos`, `atlas-cuenta`, `atlas-pendiente`, `atlas-aparte`, `atlas-cookies` | No |
| Aspecto | `atlas-grimorio`, `atlas-fondo-quieto`, `atlas-artes` | Sí |
| Partida al azar | `atlas-mesa` | Sí |

- **Cambio sobre el boceto:** hasta que alguien responda, todo sigue como hoy, y en la ventana los dos interruptores salen **encendidos**, que es la verdad. Con ellos apagados, quien ya usa la web perdería su grimorio.
- **Rechazar** borra de ese navegador lo de Aspecto y Partida y no vuelve a guardarlo. Los favoritos no se tocan. Con cuenta, ese navegador tampoco lee ni cambia el grimorio y los artes de la cuenta.
- «Rechazar» y «Aceptar todo» tienen el mismo tamaño y color.
- La respuesta dura 6 meses (la guía aconseja no pasar de 24) y se cambia desde el pie.
- Si algún día hay estadísticas o algo de terceros, ese grupo nace apagado y se vuelve a preguntar.
- Un único archivo, `permisos.js`, decide si se puede guardar; `grimorio.js`, `artes.js` y `partida.js` le preguntan.

## Protección de datos

| Obligación | Cómo se cumple |
|---|---|
| Informar | Resumen junto al formulario y texto completo en `/privacidad` |
| Pedir solo lo necesario | Correo y contraseña, nada más |
| Edad | 14 años (LOPDGDD, art. 7), con casilla sin marcar |
| Acceso y copia | «Descargar mis datos»: un JSON al momento |
| Corregir | Cambiar correo, contraseña y preferencias |
| Borrar | Al momento. Neon guarda hasta 6 horas de historial; después no queda copia restaurable por nosotros |
| No guardar de más | Sin verificar, 7 días. Sin usar en 24 meses, aviso por correo y borrado a los 30 días |
| Fugas | Ver «Si algo sale mal» |

Registro de actividades (RGPD, art. 30):

| Actividad | Datos | Base | Plazo |
|---|---|---|---|
| Cuentas | Correo, contraseña cifrada, favoritos, preferencias, sesiones | Dar el servicio pedido (art. 6.1.b) | Hasta borrar la cuenta |
| Seguridad y spam | Dirección IP o su huella, contadores | Interés legítimo (art. 6.1.f) | Un día como mucho |
| Avisos por correo | Correo | Dar el servicio pedido | Un mes en «Enviados» |

### Riesgos que quedan
- **Vercel gratis.** Su contrato de tratamiento de datos nombra solo los planes Pro y Enterprise, y sus condiciones dejan usar el contenido de los planes gratis para entrenar IA salvo que se desactive. Por eso los datos personales se guardan en Neon, no en Vercel, y Raúl desactiva ese permiso. Si la web crece, toca plan de pago u otro alojamiento.
- **Gmail personal.** No está pensado para empresas y no he comprobado que ofrezca ese contrato. Vale para familia y amigos; si crece, un servicio de correo con contrato.
- **Sin dominio propio**, Google no deja verificar la marca y su pantalla puede no enseñar nombre ni logo.
- **LSSI.** Sus datos obligatorios (nombre, NIF, domicilio) son para quien tiene actividad económica. Hoy no la hay. Anuncios, afiliados o donaciones lo cambiarían.
- No lo ha revisado un abogado. Conviene si deja de ser un proyecto personal.

## Si algo sale mal
1. Cerrar altas (`CUENTAS_REGISTRO=0`) y, si hace falta, cambiar `SECRET_KEY`: cierra todas las sesiones.
2. Cambiar las claves de Neon, Gmail y Google.
3. Apuntar qué ha pasado, cuándo, qué datos y a cuánta gente.
4. Si hay riesgo para las personas, avisar a la AEPD antes de 72 horas; si es alto, también a ellas.

Quien encuentre un fallo tiene las instrucciones en `SECURITY.md`.

## Cómo se construye
- `cuentas/`: `models.py`, `adaptador.py` (lo que se ajusta de allauth: IP, código, avisos, Google), `guardado.py` (sumar y cambiar), `limites.py`, `correos.py`, `datos.py` (descargar y borrar), `paginas.py`, `urls.py`, `admin.py`, `templates/cuentas/`, `tests/`.
- `static/comandantes/`: `permisos.js`, `cuenta.js`, `css/cuenta.css`. `favoritos.js`, `artes.js` y `grimorio.js` avisan de cada cambio y `guardado.js` lo envía.
- Solo se publican las direcciones de la tabla de arriba, no todas las de allauth.
- `limpiar_cuentas`, cada noche: sin verificar, sesiones caducadas, contadores y cuentas sin uso.
- **Migraciones:** `actualizar.yml` solo mira `comandantes/migrations` y además reimporta todas las cartas. Uno nuevo, `migrar.yml`, para `cuentas/migrations`, que también crea la tabla de la caché.
- **Publicar sin romper:** Vercel publica antes de que acabe la migración. Todo va detrás de `CUENTAS=1`: apagado, no hay enlaces, ni páginas, ni consultas a tablas nuevas. Se enciende cuando la base está lista.
- Dependencias: `django-allauth[socialaccount,mfa]` y `argon2-cffi`.

## Pruebas (antes que el código)
- **Cuentas:** alta, código bien, mal, caducado y repetido; recuperar; cambiar correo; Google nuevo, ya existente y sin verificar; borrar no deja nada.
- **Seguridad:** misma respuesta y mismo correo enviado o no según el caso; límites y topes; CSRF; una cuenta no ve ni cambia lo de otra; identificadores falsos; textos con HTML; cookies y cabeceras; `/admin` sin dos pasos; dirección falsa en `Host`.
- **Guardado:** sumar, repetidos, parejas en otro orden, tope de 200, dos dispositivos, sin conexión, salir y volver con otra cuenta.
- **Sin cuenta:** todo lo de hoy sigue igual, con `CUENTAS` apagado y encendido.
- **Cookies:** sin responder, aceptar, rechazar, elegir, cambiar y caducar.
- **Textos:** los dos idiomas, contraste en los seis grimorios, y que las fechas y plazos de la privacidad coinciden con el código.
- A mano: correos en Gmail y Outlook, Google de verdad, iPhone y Android.

## Orden de trabajo
Un PR por paso, cada uno publicable:
1. **Cookies y textos legales.** No necesita cuentas ni claves.
2. **Base:** aplicación, caché, tablas, límites y `/admin` con dos pasos.
3. **Correo y contraseña:** alta, verificar, entrar, recuperar.
4. **Guardado** en la cuenta y paso desde el navegador.
5. **Mi cuenta:** sesiones, cambiar, descargar y borrar.
6. **Google.**
7. Encender `CUENTAS`, cambiar «sin registro» en la web y en el README, y mirar todo en móviles reales.

## Lo que hace Raúl
Paso a paso en [pendiente-raul.md](pendiente-raul.md). Las claves se ponen en Vercel, nunca en el chat.

## Fuentes
- allauth: [opciones](https://github.com/pennersr/django-allauth/blob/main/docs/account/configuration.rst), [límites](https://github.com/pennersr/django-allauth/blob/main/docs/common/rate_limits.rst), [`/admin`](https://github.com/pennersr/django-allauth/blob/main/docs/common/admin.rst).
- Cookies: [guía de la AEPD](https://www.aepd.es/guias/guia-cookies.pdf). Edad e información: [LOPDGDD](https://www.boe.es/buscar/act.php?id=BOE-A-2018-16673). [LSSI](https://www.boe.es/buscar/act.php?id=BOE-A-2002-13758).
- [Contrato](https://vercel.com/legal/dpa) y [condiciones](https://vercel.com/legal/terms) de Vercel. Neon: [seguridad](https://neon.com/docs/security/compliance) y [planes](https://neon.com/docs/introduction/plans).
- Google: [verificar la marca](https://developers.google.com/identity/protocols/oauth2/production-readiness/brand-verification), [contraseñas de aplicación](https://support.google.com/accounts/answer/185833), [botón](https://developers.google.com/identity/branding-guidelines).
