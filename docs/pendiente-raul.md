# Lo que tiene que hacer Raúl

Pasos para cuando esté en el ordenador, en este orden. Las claves se escriben solo en Google y en Vercel: nunca en el chat, en un archivo ni en GitHub.

## A. Antes del PR
1. **Cuenta de Gmail del proyecto** (unos 10 minutos)
   - [ ] Contraseña nueva **lo primero**: cambiarla después anula las contraseñas de aplicación.
   - [ ] Verificación en dos pasos, en `myaccount.google.com` › Seguridad. Guardar sus códigos de reserva fuera del móvil.
   - [ ] Revisar el correo y el teléfono de recuperación de esa cuenta, y quitar accesos de aplicaciones que ya no se usen.
   - [ ] Crear una contraseña de aplicación en `myaccount.google.com/apppasswords`, llamada «Atlas del Maná». Una distinta por proyecto: así se anula una sin tocar las demás. Google la enseña una sola vez: se pega directamente en Vercel (paso 2).
2. **Vercel** › proyecto › Settings › Environment Variables
   - [ ] `CORREO_USUARIO`: la dirección de Gmail entera.
   - [ ] `CORREO_CLAVE`: la contraseña de aplicación, sin espacios.
   - [ ] Las dos solo en **Production** (ni Preview ni Development) y marcadas como **Sensitive**.
   - [ ] **No** poner `CUENTAS` todavía.
   - [ ] Desactivar el uso de datos para entrenar IA, en los ajustes del equipo.
3. **Contacto público**
   - [ ] Decidir qué dirección sale en Privacidad y Condiciones, y decirla. La verá todo el mundo. Va en `CONTACTO` (`comandantes/legal.py`).
4. **GitHub** › repositorio › Settings › Advanced Security
   - [ ] Activar «Private vulnerability reporting»: es lo que dice `SECURITY.md`.

## B. Después de fusionar el PR
5. - [ ] En GitHub › Actions, comprobar que «Preparar las tablas de las cuentas» ha acabado en verde.
   - [ ] Si dice «Hay un administrador sin correo», ponérselo en `/admin` (con las cuentas aún apagadas) y volver a lanzarlo con «Run workflow».

## C. Paso 6: Google
6. - [ ] En Google Cloud, crear el acceso y poner `GOOGLE_ID` y `GOOGLE_CLAVE` en Vercel, como en el paso 2. La guía se escribe al llegar a ese paso.

## D. Encender (al final, paso 7)
Antes de encender falta programar (no te toca a ti): el aviso y el borrado de las cuentas sin usar en 24 meses, que promete la privacidad. Cuando esté, habrá que poner `CORREO_USUARIO` y `CORREO_CLAVE` también como secretos de GitHub, porque se envía desde allí cada noche.

7. - [ ] En Vercel, `CUENTAS` = `1` en Production, y volver a desplegar.
   - [ ] Entrar en `/admin` enseguida: desde entonces se entra **con el correo**, no con el usuario. Pide poner los dos pasos con una aplicación del móvil.
   - [ ] Guardar los códigos de recuperación fuera del móvil.
8. Probar en móviles de verdad (iPhone y Android):
   - [ ] Crear una cuenta con un correo de Gmail y otra con uno de Outlook. Mirar si el código llega y si cae en spam.
   - [ ] Pedir una contraseña nueva y abrir el enlace desde el móvil.
   - [ ] En «Mi cuenta»: cambiar el correo y la contraseña, cerrar la sesión de otro dispositivo, descargar los datos y borrar una cuenta de prueba.
   - [ ] Probar un correo en español y otro desde `/en`.

## A tener en cuenta
- Cambiar `SECRET_KEY` cierra todas las sesiones y obliga a poner otra vez los dos pasos.
- Si se pierden el móvil y los códigos: `manage.py preparar_admin --sin-dos-pasos USUARIO`, con `DATABASE_URL` de producción.
- Para cortar las altas sin apagar nada: `CUENTAS_REGISTRO` = `0`. Para apagarlo todo: quitar `CUENTAS`. En los dos casos hay que volver a desplegar.
- Se envían como mucho 100 correos al día; 30 quedan guardados para recuperar contraseñas y avisar.
- **Cada mes**, vaciar «Enviados» y la papelera de ese Gmail: es lo que promete la privacidad.
- Los enlaces de los correos van a `https://el-atlas-del-mana.vercel.app`. Si cambia el dominio, se pone en la variable `WEB`.
- Los textos legales no los ha revisado un abogado.
