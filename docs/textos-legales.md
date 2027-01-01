# Textos legales

Borrador del 31-12-2026, para que Raúl lo revise. Cuenta lo que hará la web cuando existan las cuentas ([diseño](diseno-cuentas.md)).
No lo ha revisado un abogado. Entre corchetes, lo que falta por saber.
El texto que manda está en `comandantes/templates/comandantes/legal`, en los dos idiomas: lo de cuentas sale solo con `CUENTAS` encendido, y lo de entrar con Google, solo con sus claves.
Si cambia un plazo o un dato en el código, cambia aquí en el mismo PR.

---

## 1. Privacidad (`/privacidad`)

*Última actualización: [FECHA DE PUBLICACIÓN]*

**En corto:** guardamos lo mínimo, no lo vendemos, no hay publicidad y puedes borrarlo todo tú.

### Quién responde
Raúl Guirao Díaz, a título personal. El Atlas del Maná es un proyecto de aficionado, sin ánimo de lucro. Contacto: [CORREO DEL PROYECTO].

### Si no tienes cuenta
No te pedimos ningún dato. Tus favoritos, los artes, el grimorio y la mesa de la partida se quedan en tu navegador y no los recibimos.
Si envías una sugerencia o un voto, se guarda sin tu nombre ni tu correo.

### Si creas una cuenta

| Qué guardamos | Para qué |
|---|---|
| Tu correo | Entrar, comprobar que es tuyo y recuperar la cuenta |
| Tu contraseña, transformada de forma que ni nosotros podemos leerla | Entrar |
| Favoritos, artes y grimorio | Tenerlos en todos tus dispositivos |
| Fechas de alta, de último uso y de cambio de contraseña, y qué condiciones aceptaste | Cuidar la cuenta y borrar las abandonadas |
| Sesiones abiertas: navegador, sistema y fecha | Que puedas verlas y cerrarlas |
| Si entras con Google: tu número de cuenta en Google y tu correo | Reconocerte. No recibimos tu contraseña, y no guardamos tu nombre ni tu foto |

El correo es necesario para tener cuenta. La cuenta nunca es necesaria para usar la web.

### Para todos: seguridad
Para frenar el spam y los ataques contamos los intentos de cada conexión. Para eso usamos tu dirección IP, como mucho durante un día. En sugerencias y votos guardamos solo una huella cifrada, que cambia cada día y se borra por la noche. La de los votos sale también de tu cuenta o, sin ella, de tu navegador, para no contar a todos los de una misma wifi como una sola persona.

### Por qué podemos hacerlo
- **Los datos de la cuenta:** para darte el servicio que pides (RGPD, art. 6.1.b).
- **La seguridad:** por interés legítimo en proteger la web y a quienes la usan (art. 6.1.f). Puedes oponerte escribiéndonos.

No tomamos decisiones automáticas sobre ti ni hacemos perfiles.

### Cuánto tiempo
- **Tu cuenta:** hasta que la borres. Si pasas 24 meses sin usarla, te avisamos por correo y la borramos 30 días después.
- **Cuentas sin verificar:** 7 días.
- **Al borrarla:** desaparece al momento de la web. El historial de la base de datos se conserva hasta 6 horas más.
- **Los correos que te enviamos:** un mes como mucho en nuestro buzón.

### Quién más interviene
- **Vercel** aloja la web. Tu conexión pasa por sus servidores.
- **Neon** (Databricks) guarda la base de datos, en Fráncfort (Alemania).
- **Google** envía nuestros correos con Gmail y, si lo eliges, te identifica. Al desconectarlo o borrar la cuenta lo olvidamos aquí; el permiso en Google se quita en `myaccount.google.com/connections`.
- **GitHub** ejecuta las tareas de mantenimiento, como borrar las cuentas sin verificar.
- **Scryfall** sirve las imágenes de las cartas: tu navegador se las pide directamente y, al hacerlo, ve tu dirección IP.

No vendemos tus datos ni se los damos a nadie más, salvo que una ley obligue.
Son empresas de Estados Unidos, así que pueden tratar datos fuera de la Unión Europea. Puedes leer sus garantías en sus webs: [ENLACES, COMPROBADOS ANTES DE PUBLICAR].

### Tus derechos
Puedes ver, corregir, descargar y borrar tus datos en «Mi cuenta». También puedes pedírnoslo, oponerte o pedir que limitemos su uso en [CORREO DEL PROYECTO]. Respondemos en un mes como mucho.
Si crees que lo hacemos mal, puedes reclamar ante la [Agencia Española de Protección de Datos](https://www.aepd.es).

### Menores
Para crear una cuenta hay que tener 14 años. Si sabemos que alguien es menor, borramos su cuenta. Sin cuenta, la web se puede usar a cualquier edad.

### Cambios
Si cambia algo importante, avisaremos por correo a quienes tengan cuenta antes de aplicarlo.

---

## 2. Cookies (`/cookies`)

*Última actualización: [FECHA DE PUBLICACIÓN]*

Una cookie es un dato pequeño que la web guarda en tu navegador. También usamos su memoria local, que funciona parecido. Todas son nuestras; ninguna es de publicidad ni te sigue por otras webs.

### Necesarias (siempre activas)

| Nombre | Para qué | Cuánto dura |
|---|---|---|
| `sessionid` | Saber que has entrado. Solo si tienes cuenta | Hasta cerrar el navegador, o 14 días si pides mantener la sesión |
| `csrftoken` | Que nadie envíe formularios en tu nombre y que tu voto cuente una sola vez | Un año |
| `atlas-favoritos` | Los favoritos que marcas | Hasta que los quites |
| `atlas-votos` | Los votos que has dado, para enseñártelos | Hasta que borres los datos del navegador |
| `atlas-cuenta` | Saber que la copia de este navegador es de una cuenta y, al salir, recordarte que entres. No dice de quién es | Hasta que borres los datos del navegador |
| `atlas-aparte` | Favoritos de este navegador que no han pasado a la cuenta. Vuelven al salir | Hasta cerrar la sesión |
| `atlas-pendiente` | Cambios hechos sin conexión. Solo si tienes cuenta | Hasta que se envían |
| `atlas-cookies` | Recordar lo que elegiste aquí | 6 meses |

### Aspecto (puedes apagarlas)

| Nombre | Para qué | Cuánto dura |
|---|---|---|
| `atlas-grimorio` | El grimorio que elegiste | Hasta que lo cambies |
| `atlas-fondo-quieto` | Si paraste el fondo | Hasta que lo cambies |
| `atlas-artes` | Los artes que elegiste | Hasta que vuelvas al de siempre |

Sin ellas, cada visita empieza con el grimorio Atlas y los artes de siempre.

### Partida al azar (puedes apagarla)

| Nombre | Para qué | Cuánto dura |
|---|---|---|
| `atlas-mesa` | Los jugadores y mazos de tu última mesa | Hasta que la cambies |

### Cambiar de idea
En «Cookies», al pie de cualquier página. Si rechazas, borramos de este navegador lo que habían guardado. También puedes borrar todo desde los ajustes del navegador.

### Textos del aviso
- **Título:** ¿Guardamos tus preferencias?
- **Texto:** Usamos lo necesario para que la web funcione y, si quieres, recordamos tu grimorio, tus artes y tu mesa. Nada es de publicidad.
- **Botones:** Rechazar · Aceptar todo · Ver más y elegir. **Enlace:** Privacidad

---

## 3. Condiciones (`/condiciones`)

*Versión 1 · [FECHA DE PUBLICACIÓN]*

### Qué es esto
El Atlas del Maná es una web gratuita de aficionados para encontrar comandantes de Magic: The Gathering. La lleva Raúl Guirao Díaz a título personal. Contacto: [CORREO DEL PROYECTO].

### Usarla
Es gratis y no hace falta cuenta. No la uses para atacarla, saturarla, enviar spam ni hacer daño a otras personas. La API tiene un límite de peticiones; respétalo.

### Tu cuenta
- Es opcional y gratuita. Hay que tener 14 años y un correo propio.
- Cuida tu contraseña. Si crees que alguien ha entrado, cámbiala y cierra las demás sesiones.
- Puedes borrarla cuando quieras, sin dar explicaciones.
- Podemos cerrar una cuenta que se use para atacar la web o hacer daño. Te lo diremos por correo, con el motivo, salvo que avisar cree un riesgo.

### Lo que nos envías
Si mandas una sugerencia, podemos usarla para mejorar la web, sin deberte nada y sin publicar quién eres. No envíes datos personales ni nada que no sea tuyo.

### De quién es cada cosa
El código, los textos y el diseño propios son de Raúl Guirao Díaz, con todos los derechos reservados.
El Atlas del Maná es contenido de fans no oficial, permitido por la Fan Content Policy. No está aprobado ni respaldado por Wizards. Parte del material es propiedad de Wizards of the Coast. ©Wizards of the Coast LLC.
Los datos y las imágenes son de Scryfall; los de torneos, de TopDeck.gg; los de combos, de Commander Spellbook. No tenemos relación con ellos.

### Hasta dónde llegamos
Ponemos cuidado, pero es un proyecto personal: puede haber errores, precios aproximados o ratos sin servicio. Descarga tus datos si te importan. Nada de esto limita los derechos que te da la ley.

### Cambios y cierre
Si cambian las condiciones, avisaremos a quienes tengan cuenta con 15 días. Si la web cierra, avisaremos con 30 días, siempre que se pueda, para que descargues tus favoritos.

### Ley
Se aplica la ley española, sin quitarte la protección que te dé la de tu país si eres consumidor.

---

## 4. Textos cortos

**Junto a «Crear cuenta»**
> ☐ Tengo 14 años o más y acepto las condiciones. He leído la política de privacidad.
>
> Raúl Guirao usa tu correo solo para tu cuenta. Puedes descargar o borrar tus datos cuando quieras. Más en Privacidad.

**Con Google, la primera vez:** la misma casilla, antes de crear la cuenta.

**Pie de la web**
> Privacidad · Cookies · Condiciones
>
> Web gratuita, sin publicidad ni cookies de seguimiento. La cuenta es opcional: sin ella, tus favoritos, artes, grimorio y mesa se quedan en tu dispositivo.

**Página de favoritos**
> Sin cuenta: Se guardan solo en este dispositivo. Si borras los datos del navegador, se pierden.
>
> Con cuenta: Guardados en tu cuenta. Los tienes en todos tus dispositivos.

**Pie de los correos**
> Correo automático de una web de fans gratuita, no oficial de Wizards of the Coast. No enviamos publicidad.

---

## 5. En GitHub

**README.** «gratis y sin registro» pasa a «gratis y sin necesidad de registrarse». «Favoritos guardados en el dispositivo, sin registro…» pasa a «Favoritos en el dispositivo o, si quieres, en una cuenta opcional…». Y un apartado nuevo:

> ## Privacidad y seguridad
> La cuenta es opcional. Se guarda el correo, la contraseña cifrada con Argon2id y lo que marcas; nada de publicidad ni seguimiento. Más en [Privacidad](https://el-atlas-del-mana.vercel.app/privacidad). Para avisar de un fallo de seguridad, [SECURITY.md](SECURITY.md).

**SECURITY.md**, nuevo:

> # Seguridad
> Si encuentras un fallo, no lo publiques en un issue. Escribe a [CORREO DEL PROYECTO] o usa «Report a vulnerability» en la pestaña Security.
>
> Cuenta qué has visto y cómo repetirlo. No mires, cambies ni guardes datos de otras personas, y no satures la web.
>
> Respondo en cuanto puedo, normalmente en una semana. Es un proyecto personal y no hay recompensas, pero sí agradecimiento.
>
> Solo se mantiene la versión publicada.

**LICENSE** no cambia: ya habla del código. Las condiciones de la web van aparte.

---

## 6. Antes de publicar
- [ ] Rellenar los corchetes.
- [ ] Repasar los contratos y garantías de Vercel, Neon, Google y GitHub, y enlazarlos.
- [x] Traducir al inglés; si no coinciden, manda el español.
- [x] Comprobar que cada plazo coincide con el código.
- [x] Publicar por partes: lo de cuentas, solo cuando existan.
