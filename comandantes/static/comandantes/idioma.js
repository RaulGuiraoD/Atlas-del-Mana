// Los textos de los demás scripts, en el idioma de la página. Se escriben en español y aquí está su traducción.
const Idioma = (() => {
  const EN = {
    "Arte anterior": "Previous art",
    "Arte siguiente": "Next art",
    "Artes de {nombre}": "Art for {nombre}",
    "Arte {n} de {total}: {origen}": "Art {n} of {total}: {origen}",
    "Elige una opción.": "Pick an option.",
    "Escribe un nombre para buscar.": "Type a name to search.",
    "Escribe el nombre de un comandante.": "Type a commander's name.",
    "Revisa este campo.": "Check this field.",
    "Cancelar": "Cancel",
    "¿Votar «{estilo}»?": "Vote “{estilo}”?",
    "Contará como tu forma de jugar {carta}. Hoy aún podrás cambiarlo o quitarlo.": "It will count as how you play {carta}. You can still change or remove it today.",
    "Votar": "Vote",
    "Encendido": "On",
    "Parado": "Off",
    "Encender": "Turn on",
    "Parar": "Stop",
    "Ver la demostración": "Play the demo",
    "Parar la demostración": "Pause the demo",
    "Guardado.": "Saved.",
    "Escribe al menos {n} letras.": "Type at least {n} letters.",
    "Elige tus colores": "Choose your colors",
    "Me da igual": "Any",
    "Enlace copiado": "Link copied",
    "Compartir": "Share",
    "{n} de {total}": "{n} of {total}",
    "Elegido: {estilos}": "Chosen: {estilos}",
    "Te falta marcar: {filtros}.": "Still to choose: {filtros}.",
    "{n} marcadas": "{n} selected",
    "Este navegador no deja guardar favoritos.": "This browser does not allow saving favorites.",
    "Deshacer": "Undo",
    "1 favorito": "1 favorite",
    "{n} favoritos": "{n} favorites",
    "1 arte elegido": "1 chosen art",
    "{n} artes elegidos": "{n} chosen arts",
    "tu grimorio": "your grimoire",
    "Tu cuenta está llena: {n} se quedan en este dispositivo y volverán al cerrar la sesión.": "Your account is full: {n} stay on this device and will come back when you sign out.",
    "Tu grimorio ya viaja contigo": "Your grimoire now travels with you",
    "Hemos pasado a tu cuenta lo que tenías en este dispositivo: {lista}.": "We have moved what you had on this device to your account: {lista}.",
    "¿Volver a los artes de siempre?": "Back to the usual art?",
    "Se quitan los que has elegido, en todos tus dispositivos.": "The ones you chose are removed, on all your devices.",
    "Quitar": "Remove",
    "No son míos": "They aren’t mine",
    "Perfecto": "Perfect",
    "Quitar de favoritos": "Remove from favorites",
    "Guardar en favoritos": "Save to favorites",
    "y": "and",
    "Has llegado al máximo de {n} favoritos. Quita alguno para guardar otro.": "You have reached the limit of {n} favorites. Remove one to save another.",
    "{carta}: fuera de favoritos.": "{carta}: removed from favorites.",
    "{carta} en favoritos": "{carta} in favorites",
    "Parecidos": "Similar",
    "Coincide en: ": "In common: ",
    "Porque te ha gustado {carta}": "Because you liked {carta}",
    "Comandante que ha traído": "Commander they brought",
    "Añadir": "Add",
    "Hace falta al menos un comandante por jugador.": "You need at least one commander per player.",
    "Cada jugador necesita algún comandante.": "Every player needs a commander.",
    "¿Borrar la mesa?": "Clear the table?",
    "Se quitarán todos los jugadores y sus comandantes.": "All players and their commanders will be removed.",
    "Borrar": "Clear",
    "¡A jugar!": "Time to play!",
    "Repetir sorteo": "Draw again",
    "Cambiar la mesa": "Edit the table",
    "Borrar la mesa": "Clear the table",
    "Reroll usado": "Reroll used",
    "Jugar con este": "Play this one",
    "Barajar": "Shuffle",
    "Atrás": "Back",
    "Comandante de {jugador}": "Commander for {jugador}",
    "Nombre del jugador {n}": "Name of player {n}",
    "Jugador {n}": "Player {n}",
    "Quitar {que}": "Remove {que}",
    "Turno {n} de {total}": "Turn {n} of {total}",
    "Del mazo de {jugador}": "From {jugador}'s decks",
    "En esta descripción: ": "In this description: ",
    "Ejemplo anterior": "Previous example",
    "Ejemplo siguiente": "Next example",
    "Capítulos": "Chapters",
    "Buscar en el índice…": "Search the index…",
    "Buscar en {que}": "Search {que}",
  };
  const ingles = document.documentElement.lang === "en";
  const raiz = ingles ? "/en" : "";

  // «{n}» se cambia por su dato.
  function t(texto, datos = {}) {
    const elegido = (ingles && EN[texto]) || texto;
    return elegido.replace(/\{(\w+)\}/g, (hueco, clave) => datos[clave] ?? hueco);
  }

  // La página puede haber cambiado de dirección sin recargarse: se mira al pulsar.
  document.addEventListener("click", (e) => {
    const enlace = e.target.closest(".cambia-idioma");
    if (!enlace) return;
    const ruta = location.pathname;
    enlace.href = (ingles ? ruta.replace(/^\/en(?=\/|$)/, "") || "/" : `/en${ruta}`) + location.search + location.hash;
  }, true);

  return { t, raiz, actual: ingles ? "en" : "es" };
})();
