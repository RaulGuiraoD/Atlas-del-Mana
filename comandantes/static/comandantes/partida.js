// Partida al azar: todo ocurre en el dispositivo; solo se consultan los nombres.
const CLAVE = "atlas-mesa";
const MAXIMO = 8;
const preparar = document.querySelector(".preparar");
const turno = document.querySelector(".turno");
const final = document.querySelector(".final");
const lista = document.querySelector(".jugadores");
const cuantos = document.querySelector(".cuantos");
const aviso = preparar.querySelector(".aviso");
const abanico = preparar.querySelector(".abanico");
// Dorso de las cartas de Magic, servido por Scryfall.
const DORSO = "https://backs.scryfall.io/large/0/a/0aeebaf5-8c7d-4636-9e82-8c27447861f7.jpg";
let mesa = leer();

// turno: null mientras se prepara; el índice del jugador; o el total al acabar.
function leer() {
  try {
    const guardada = JSON.parse(localStorage.getItem(CLAVE));
    if (Array.isArray(guardada?.jugadores)) return guardada;
  } catch {}
  return { modo: "suyos", jugadores: [], turno: null };
}

function recordar() {
  try { Permisos.guardar(CLAVE, JSON.stringify(mesa)); } catch {}
}

function guardar() {
  recordar();
  pintar();
}

const azar = (opciones) => opciones[Math.floor(Math.random() * opciones.length)];

function apuntar(jugador, texto, carta) {
  // Lo que no esté en el catálogo (una pareja, por ejemplo) entra tal cual.
  const nuevo = carta ? { nombre: carta.nombre, imagen: carta.imagen, url: carta.url_scryfall } : { nombre: texto };
  if (jugador.comandantes.length >= 20 || jugador.comandantes.some((c) => c.nombre === nuevo.nombre)) return;
  jugador.comandantes.push(nuevo);
  guardar();
}

function traer(jugador, i) {
  const campo = crear("input", { className: "linea", maxLength: 100, required: true, autocomplete: "off", spellcheck: false, placeholder: Idioma.t("Comandante que ha traído") });
  const opciones = desplegable(campo, `opciones-${i}`, (c) => elegir(c));
  campo.setAttribute("aria-label", Idioma.t("Comandante de {jugador}", { jugador: quien(i) }));

  function elegir(carta) {
    const texto = campo.value.trim();
    campo.value = "";
    opciones.cerrar();
    apuntar(jugador, texto, carta);
    lista.children[i]?.querySelector(".traer input")?.focus();
  }

  const formulario = crear("form", { className: "traer" }, campo,
    crear("button", { className: "boton otro", textContent: Idioma.t("Añadir") }));
  formulario.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (opciones.marcada()) return elegir(opciones.marcada());
    const texto = campo.value.trim();
    if (!texto) return;
    opciones.cerrar();
    let carta = conocidas.get(limpio(texto));
    if (!carta) {
      const halladas = await consultar(texto);
      carta = conocidas.get(limpio(texto));
      if (!carta && halladas.length > 1) { campo.focus(); return opciones.mostrar(halladas); }
      carta ??= halladas[0];
    }
    elegir(carta);
  });
  return crear("div", { className: "buscar-carta" }, formulario, opciones.nodo);
}

function ficha(jugador, i) {
  const nombre = crear("input", { className: "linea nombre", value: jugador.nombre, maxLength: 30, autocomplete: "off", spellcheck: false, placeholder: Idioma.t("Jugador {n}", { n: i + 1 }) });
  nombre.setAttribute("aria-label", Idioma.t("Nombre del jugador {n}", { n: i + 1 }));
  const buscador = traer(jugador, i);
  // Sin repintar: se perdería el campo que se acaba de tocar.
  nombre.addEventListener("change", () => {
    jugador.nombre = nombre.value.trim();
    buscador.querySelector("input").setAttribute("aria-label", Idioma.t("Comandante de {jugador}", { jugador: quien(i) }));
    recordar();
  });
  const suyos = crear("ul", { className: "traidos" }, ...jugador.comandantes.map((c, n) => {
    const quitar = crear("button", { type: "button", className: "quitar", textContent: "×" });
    quitar.setAttribute("aria-label", Idioma.t("Quitar {que}", { que: c.nombre }));
    quitar.addEventListener("click", () => { jugador.comandantes.splice(n, 1); guardar(); });
    return crear("li", {}, naipe(c), quitar);
  }));
  return crear("li", { className: "jugador" }, nombre, suyos, buscador);
}

const quien = (i) => mesa.jugadores[i].nombre || Idioma.t("Jugador {n}", { n: i + 1 });
const carta = ({ de, n }) => mesa.jugadores[de].comandantes[n];

// Mazos que le pueden tocar: los suyos, o los de todos sin los ya cogidos.
function mazos(i) {
  const cogidos = new Set(mesa.jugadores.slice(0, i).map((j) => `${j.elegido.de}-${j.elegido.n}`));
  return mesa.jugadores.flatMap((j, de) => j.comandantes.map((_, n) => ({ de, n })))
    .filter((m) => (mesa.modo === "todos" ? !cogidos.has(`${m.de}-${m.n}`) : m.de === i));
}

const otros = (i) => mazos(i).filter((m) => {
  const actual = mesa.jugadores[i].elegido;
  return !actual || m.de !== actual.de || m.n !== actual.n;
});

function boton(texto, clase, accion) {
  const nodo = crear("button", { type: "button", className: `boton ${clase}`, textContent: texto });
  nodo.addEventListener("click", accion);
  return nodo;
}

const dorso = () => crear("img", { className: "naipe dorso-carta", src: DORSO, alt: "", width: 488, height: 680 });

// El mazo boca abajo se abre y se cierra antes de enseñar la carta.
async function barajar(hueco) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  hueco.classList.add("barajando");
  await new Promise((listo) => setTimeout(listo, 1800));
}

async function sacar(i) {
  const jugador = mesa.jugadores[i];
  jugador.elegido = azar(otros(i));
  // Se guarda antes de la animación: recargar no sirve de reroll.
  recordar();
  const hueco = turno.querySelector(".mazo");
  for (const b of turno.querySelectorAll("button")) b.disabled = true;
  turno.querySelector(".elegido")?.remove();
  hueco.replaceChildren(dorso(), dorso(), dorso());
  await barajar(hueco);
  pintar();
}

function pintarTurno(i) {
  const jugador = mesa.jugadores[i];
  const hueco = crear("div", { className: "mazo" });
  const botones = crear("div", { className: "mandos" });
  const partes = [
    crear("p", { textContent: Idioma.t("Turno {n} de {total}", { n: i + 1, total: mesa.jugadores.length }) }),
    crear("h2", { textContent: quien(i) }),
    hueco,
  ];
  if (jugador.elegido) {
    const sale = carta(jugador.elegido);
    hueco.append(sale.url ? crear("a", { href: sale.url, target: "_blank", rel: "noopener" }, naipe(sale)) : naipe(sale));
    partes.push(crear("strong", { className: "elegido", textContent: sale.nombre }));
    if (jugador.elegido.de !== i) partes.push(crear("p", { textContent: Idioma.t("Del mazo de {jugador}", { jugador: quien(jugador.elegido.de) }) }));
    const otra = boton(jugador.reroll ? Idioma.t("Reroll usado") : "Reroll", "otro reroll", () => {
      jugador.reroll = true;
      sacar(i);
    });
    otra.disabled = jugador.reroll || !otros(i).length;
    botones.append(boton(Idioma.t("Jugar con este"), "jugar", () => { mesa.turno++; guardar(); }), otra);
  } else {
    hueco.append(dorso(), dorso(), dorso());
    botones.append(boton(Idioma.t("Barajar"), "barajar", () => sacar(i)));
  }
  botones.append(boton(Idioma.t("Atrás"), "suave editar", editar));
  turno.replaceChildren(...partes, botones);
}

function pintarFinal() {
  const resumen = crear("ul", { className: "jugadores" }, ...mesa.jugadores.map((j, i) => {
    const sale = carta(j.elegido);
    const nodo = crear("li", { className: "jugador" }, crear("h3", { textContent: quien(i) }), naipe(sale),
      crear("strong", { textContent: sale.nombre }));
    if (j.elegido.de !== i) nodo.append(crear("small", { textContent: Idioma.t("Del mazo de {jugador}", { jugador: quien(j.elegido.de) }) }));
    return nodo;
  }));
  final.replaceChildren(
    crear("h2", { textContent: Idioma.t("¡A jugar!") }),
    resumen,
    crear("div", { className: "mandos" },
      boton(Idioma.t("Repetir sorteo"), "repetir", empezar),
      boton(Idioma.t("Cambiar la mesa"), "otro editar", editar),
      boton(Idioma.t("Borrar la mesa"), "suave vaciar", vaciar)),
  );
}

function empezar() {
  for (const j of mesa.jugadores) Object.assign(j, { elegido: null, reroll: false });
  mesa.turno = 0;
  guardar();
}

function editar() {
  mesa.turno = null;
  guardar();
}

async function vaciar() {
  const borrar = await Avisos.confirmar({
    titulo: Idioma.t("¿Borrar la mesa?"),
    texto: Idioma.t("Se quitarán todos los jugadores y sus comandantes."),
    si: Idioma.t("Borrar"),
  });
  if (!borrar) return;
  mesa = { modo: "suyos", jugadores: [], turno: null };
  guardar();
}

function pintar() {
  const fase = mesa.turno === null ? preparar : mesa.turno < mesa.jugadores.length ? turno : final;
  for (const seccion of [preparar, turno, final]) seccion.hidden = seccion !== fase;
  aviso.hidden = true;
  if (fase === turno) return pintarTurno(mesa.turno);
  if (fase === final) return pintarFinal();
  for (const b of cuantos.querySelectorAll("button")) {
    b.setAttribute("aria-pressed", String(Number(b.textContent) === mesa.jugadores.length));
  }
  preparar.querySelector(`[value=${mesa.modo}]`).checked = true;
  for (const parte of preparar.querySelectorAll(".modo, .mandos")) parte.hidden = !mesa.jugadores.length;
  lista.replaceChildren(...mesa.jugadores.map(ficha));
  abanico.hidden = mesa.jugadores.length > 0;
  if (!abanico.hidden) abrirAbanico(4);
}

// Antes de elegir cuántos, un dorso por jugador: cambia al pasar por los números.
function abrirAbanico(n) {
  while (abanico.children.length > n) abanico.lastChild.remove();
  while (abanico.children.length < n) abanico.append(dorso());
  [...abanico.children].forEach((d, i) => d.style.setProperty("--giro", i - (n - 1) / 2));
}

for (let n = 1; n <= MAXIMO; n++) {
  const numero = boton(String(n), "suave", () => {
    while (mesa.jugadores.length < n) mesa.jugadores.push({ nombre: mesa.jugadores.length ? "" : preparar.dataset.apodo ?? "", comandantes: [], elegido: null, reroll: false });
    mesa.jugadores.length = n;
    guardar();
  });
  for (const llegar of ["pointerenter", "focus"]) numero.addEventListener(llegar, () => abanico.hidden || abrirAbanico(n));
  cuantos.append(numero);
}

preparar.querySelector(".modo").addEventListener("change", (e) => { mesa.modo = e.target.value; guardar(); });

preparar.querySelector(".sortear").addEventListener("click", () => {
  const total = mesa.jugadores.reduce((suma, j) => suma + j.comandantes.length, 0);
  const falta = mesa.modo === "todos"
    ? total < mesa.jugadores.length && Idioma.t("Hace falta al menos un comandante por jugador.")
    : mesa.jugadores.some((j) => !j.comandantes.length) && Idioma.t("Cada jugador necesita algún comandante.");
  if (!falta) return empezar();
  aviso.textContent = falta;
  aviso.hidden = false;
});

preparar.querySelector(".vaciar").addEventListener("click", vaciar);

pintar();
