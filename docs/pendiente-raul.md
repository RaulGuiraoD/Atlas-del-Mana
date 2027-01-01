# Lo que tiene que hacer Raúl

Pasos para cuando esté en el ordenador, en este orden. Las claves se escriben solo en Google y en Vercel: nunca en el chat, en un archivo ni en GitHub.

## A. Antes del PR
1. **Cuenta de Gmail del proyecto** (unos 10 minutos)
   - [x] Contraseña nueva **lo primero**: cambiarla después anula las contraseñas de aplicación.
   - [x] Nombre «Proyectos Raúl» y dirección neutra, `contacto.rgapps@gmail.com`. La de Stokka sigue valiendo como alternativa.
   - [x] Verificación en dos pasos, en `myaccount.google.com` › Seguridad. Guardar sus códigos de reserva fuera del móvil.
   - [x] Revisar el correo y el teléfono de recuperación de esa cuenta, y quitar accesos de aplicaciones que ya no se usen.
   - [x] Crear una contraseña de aplicación en `myaccount.google.com/apppasswords`, llamada «Atlas del Maná». Una distinta por proyecto: así se anula una sin tocar las demás. Google la enseña una sola vez: se pega directamente en Vercel (paso 2).
2. **Vercel** › proyecto › Settings › Environment Variables
   - [x] `CORREO_USUARIO`: la dirección de Gmail entera.
   - [x] `CORREO_CLAVE`: la contraseña de aplicación, sin espacios.
   - [x] Las dos solo en **Production** (ni Preview ni Development) y marcadas como **Sensitive**.
   - [x] Desactivar el uso de datos para entrenar IA, en los ajustes del equipo.
3. **Contacto público**
   - [x] Decidir qué dirección sale en Privacidad y Condiciones, y decirla. La verá todo el mundo. Va en `CONTACTO` (`comandantes/legal.py`).
4. **GitHub** › repositorio › Settings › Advanced Security
   - [x] Activar «Private vulnerability reporting»: es lo que dice `SECURITY.md`.

## B. Después de fusionar el PR
5. - [x] En GitHub › Actions, comprobar que «Preparar las tablas de las cuentas» ha acabado en verde.
   - [x] Si dice «Hay un administrador sin correo», ponérselo en `/admin` (con las cuentas aún apagadas) y volver a lanzarlo con «Run workflow».

## C. Paso 6: Google
6. **Google Cloud** (unos 15 minutos, gratis y sin tarjeta), en `console.cloud.google.com`, con el Gmail del proyecto. Los nombres de los menús pueden cambiar un poco.
   - [x] Crear un proyecto llamado «Atlas del Maná». Si ofrece activar la facturación o la prueba gratuita, no hace falta.
   - [x] Buscar **Google Auth Platform** y empezar: nombre «El Atlas del Maná», el correo del proyecto para asistencia y contacto, y público **Externo**.
   - [x] En **Información de la marca**: página principal `https://el-atlas-del-mana.vercel.app`, privacidad `https://el-atlas-del-mana.vercel.app/privacidad` y condiciones `https://el-atlas-del-mana.vercel.app/condiciones`. **Sin subir logo**: con logo pide una verificación que necesita dominio propio.
   - [x] En **Acceso a los datos**, solo `openid` y `.../auth/userinfo.email`. Nada más.
   - [x] En **Clientes** › crear cliente › **Aplicación web**. En «URI de redireccionamiento autorizados», estas dos, tal cual:
     - `https://el-atlas-del-mana.vercel.app/cuenta/google/vuelta`
     - `https://el-atlas-del-mana.vercel.app/en/cuenta/google/vuelta`
   - [x] Copiar el ID y el secreto **directamente en Vercel**: `GOOGLE_ID` y `GOOGLE_CLAVE`, solo en Production y Sensitive. El secreto solo se enseña una vez.
   - [x] En **Público**, pulsar «Publicar aplicación». En «Prueba» solo entran las personas que apuntes a mano.
   - El botón de Google sale solo cuando están las dos claves y `CUENTAS` encendido.

## D. Encender (al final, paso 7)
7. - [x] En GitHub › Settings › Secrets and variables › Actions, `CORREO_USUARIO` y `CORREO_CLAVE`, con lo mismo que en Vercel. Cada noche se avisa desde allí a quien lleve 24 meses sin usar su cuenta. Sin ellos no se borra a nadie, y la tarea «Limpiar» sale en rojo cuando haya alguien a quien avisar.
   - [x] **No encender sin la dirección pública del punto 3**: sin ella, quien quiera ejercer sus derechos tendría que escribir en GitHub, a la vista de todos.
   - [x] En Vercel, `CUENTAS` = `1` en Production, y volver a desplegar.
   - [x] Entrar en `/admin` enseguida: desde entonces se entra **con el correo**, no con el usuario. Pide poner los dos pasos con una aplicación del móvil.
   - [x] Guardar los códigos de recuperación fuera del móvil.
   - [ ] Borrar la cuenta de prueba de `contacto.rgapps@gmail.com` desde «Mi cuenta» (pide un código).
8. Probado en el ordenador:
   - [x] Crear una cuenta con un correo de Gmail: el código llega y no cae en spam.
   - [x] Entrar con Google con una cuenta nueva.
   - [ ] Entrar con Google con el correo de una cuenta que ya exista: debe unirse y avisar por correo.
   - [x] Pedir una contraseña nueva y abrir el enlace.
   - [x] En «Mi cuenta»: descargar los datos y borrar una cuenta de prueba.
   - [ ] En «Mi cuenta»: cambiar el correo y la contraseña, y cerrar la sesión de otro dispositivo.
   - [x] Probar un correo en español y otro desde `/en`.
   - [ ] Repetirlo en un iPhone y un Android de verdad, y con un correo de Outlook si alguien tiene.

## E. Cuando se publique el perfil y la guía
9. - [ ] En `/admin` › Votos, elegir todos y eliminarlos, para empezar de cero con la confirmación ya puesta.

## A tener en cuenta
- Cambiar `SECRET_KEY` cierra todas las sesiones y obliga a poner otra vez los dos pasos.
- Si se pierden el móvil y los códigos: `manage.py preparar_admin --sin-dos-pasos USUARIO`, con `DATABASE_URL` de producción.
- Para cortar las altas sin apagar nada: `CUENTAS_REGISTRO` = `0`. Para apagarlo todo: quitar `CUENTAS`. En los dos casos hay que volver a desplegar.
- Se envían como mucho 100 correos al día; 30 quedan guardados para recuperar contraseñas y avisar.
- **Cada mes**, vaciar «Enviados» y la papelera de ese Gmail: es lo que promete la privacidad.
- Los enlaces de los correos van a `https://el-atlas-del-mana.vercel.app`. Si cambia el dominio, se pone en la variable `WEB`.
- Si cambian las condiciones, hay que avisar por correo 15 días antes a quienes tengan cuenta. Ese envío no está programado: se hace cuando haga falta.
- Los textos legales no los ha revisado un abogado.
