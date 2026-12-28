// Partida al azar: todo ocurre en el dispositivo; solo se consultan los nombres.
const CLAVE = "atlas-mesa";
const MAXIMO = 8;
const preparar = document.querySelector(".preparar");
const turno = document.querySelector(".turno");
const final = document.querySelector(".final");
const lista = document.querySelector(".jugadores");
const cuantos = document.querySelector(".cuantos");
const aviso = preparar.querySelector(".aviso");
// Dorso de las cartas de Magic, servido por Scryfall.
const DORSO = "https://backs.scryfall.io/large/0/a/0aeebaf5-8c7d-4636-9e82-8c27447861f7.jpg";
const conocidas = new Map();
let mesa = leer();

// turno: null mientras se prepara; el índice del jugador; o el total al acabar.
function leer() {
  try {
    const guardada = JSON.parse(localStorage.getItem(CLAVE));
    if (Array.isArray(guardada?.jugadores)) return guardada;
  } catch {}
  return { modo: "suyos", jugadores: [], turno: null };
}

function guardar() {
  try { localStorage.setItem(CLAVE, JSON.stringify(mesa)); } catch {}
  pintar();
}

function crear(etiqueta, propiedades = {}, ...hijos) {
  const nodo = Object.assign(document.createElement(etiqueta), propiedades);
  nodo.append(...hijos);
  return nodo;
}

const limpio = (t) => t.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().trim();
const azar = (opciones) => opciones[Math.floor(Math.random() * opciones.length)];

async function consultar(texto) {
  try {
    const respuesta = await fetch("/api/nombres?" + new URLSearchParams({ q: texto }));
    if (!respuesta.ok) return [];
    const cartas = await respuesta.json();
    for (const c of cartas) {
      conocidas.set(limpio(c.nombre), c);
      conocidas.set(limpio(c.nombre_en), c);
    }
    return cartas;
  } catch {
    return [];
  }
}

function apuntar(jugador, texto, carta) {
  // Lo que no esté en el catálogo (una pareja, por ejemplo) entra tal cual.
  const nuevo = carta ? { nombre: carta.nombre, imagen: carta.imagen, url: carta.url_scryfall } : { nombre: texto };
  if (jugador.comandantes.length >= 20 || jugador.comandantes.some((c) => c.nombre === nuevo.nombre)) return;
  jugador.comandantes.push(nuevo);
  guardar();
}

// Campo con desplegable propio: cada opción, con su carta en pequeño.
function traer(jugador, i) {
  const campo = crear("input", { className: "linea", maxLength: 100, required: true, autocomplete: "off", spellcheck: false, placeholder: "Comandante que ha traído" });
  const desplegable = crear("ul", { className: "opciones-carta", id: `opciones-${i}`, hidden: true });
  desplegable.setAttribute("role", "listbox");
  campo.setAttribute("role", "combobox");
  campo.setAttribute("aria-controls", desplegable.id);
  campo.setAttribute("aria-expanded", "false");
  campo.setAttribute("aria-label", `Comandante de ${quien(i)}`);
  let cartas = [];
  let marcada = -1;
  let espera;

  function mostrar(lista) {
    cartas = lista;
    marcada = -1;
    desplegable.hidden = !lista.length;
    campo.setAttribute("aria-expanded", String(lista.length > 0));
    desplegable.replaceChildren(...lista.map((c) => {
      const mini = naipe(c);
      mini.alt = "";
      const opcion = crear("li", {}, mini, crear("span", { textContent: c.nombre }));
      opcion.setAttribute("role", "option");
      // Antes de que el campo pierda el foco.
      opcion.addEventListener("pointerdown", (e) => e.preventDefault());
      opcion.addEventListener("click", () => elegir(c));
      return opcion;
    }));
  }

  function elegir(carta) {
    const texto = campo.value.trim();
    clearTimeout(espera);
    campo.value = "";
    mostrar([]);
    apuntar(jugador, texto, carta);
    lista.children[i]?.querySelector(".traer input")?.focus();
  }

  campo.addEventListener("input", () => {
    clearTimeout(espera);
    const texto = campo.value.trim();
    if (texto.length < 3) return mostrar([]);
    espera = setTimeout(async () => {
      const halladas = await consultar(texto);
      if (campo.value.trim() === texto) mostrar(halladas); // si no, ya es otra búsqueda
    }, 300);
  });

  campo.addEventListener("keydown", (e) => {
    if (e.key === "Escape") return mostrar([]);
    const paso = { ArrowDown: 1, ArrowUp: -1 }[e.key];
    if (!paso || !cartas.length) return;
    e.preventDefault();
    marcada = (marcada + paso + cartas.length) % cartas.length;
    [...desplegable.children].forEach((o, n) => o.setAttribute("aria-selected", String(n === marcada)));
    desplegable.children[marcada].scrollIntoView({ block: "nearest" });
  });
  campo.addEventListener("blur", () => mostrar([]));

  const formulario = crear("form", { className: "traer" }, campo,
    crear("button", { className: "boton otro", textContent: "Añadir" }));
  formulario.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (marcada >= 0) return elegir(cartas[marcada]);
    const texto = campo.value.trim();
    if (!texto) return;
    clearTimeout(espera);
    let carta = conocidas.get(limpio(texto));
    if (!carta) {
      const halladas = await consultar(texto);
      carta = conocidas.get(limpio(texto));
      if (!carta && halladas.length > 1) { campo.focus(); return mostrar(halladas); }
      carta ??= halladas[0];
    }
    elegir(carta);
  });
  return crear("div", { className: "buscar-carta" }, formulario, desplegable);
}

// La carta como imagen; si no la tenemos, su nombre.
function naipe(carta) {
  if (!carta.imagen) return crear("span", { className: "naipe sin-imagen", textContent: carta.nombre });
  return crear("img", { className: "naipe", src: carta.imagen, alt: carta.nombre, width: 488, height: 680 });
}

function ficha(jugador, i) {
  const nombre = crear("input", { className: "linea nombre", value: jugador.nombre, maxLength: 30, autocomplete: "off", spellcheck: false, placeholder: `Jugador ${i + 1}` });
  nombre.setAttribute("aria-label", `Nombre del jugador ${i + 1}`);
  nombre.addEventListener("change", () => { jugador.nombre = nombre.value.trim(); guardar(); });
  const suyos = crear("ul", { className: "traidos" }, ...jugador.comandantes.map((c, n) => {
    const quitar = crear("button", { type: "button", className: "quitar", textContent: "×" });
    quitar.setAttribute("aria-label", `Quitar ${c.nombre}`);
    quitar.addEventListener("click", () => { jugador.comandantes.splice(n, 1); guardar(); });
    return crear("li", {}, naipe(c), quitar);
  }));
  return crear("li", { className: "jugador" }, nombre, suyos, traer(jugador, i));
}

const quien = (i) => mesa.jugadores[i].nombre || `Jugador ${i + 1}`;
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
  try { localStorage.setItem(CLAVE, JSON.stringify(mesa)); } catch {}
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
    crear("p", { textContent: `Turno ${i + 1} de ${mesa.jugadores.length}` }),
    crear("h2", { textContent: quien(i) }),
    hueco,
  ];
  if (jugador.elegido) {
    const sale = carta(jugador.elegido);
    hueco.append(sale.url ? crear("a", { href: sale.url, target: "_blank", rel: "noopener" }, naipe(sale)) : naipe(sale));
    partes.push(crear("strong", { className: "elegido", textContent: sale.nombre }));
    if (jugador.elegido.de !== i) partes.push(crear("p", { textContent: `Del mazo de ${quien(jugador.elegido.de)}` }));
    const otra = boton(jugador.reroll ? "Reroll usado" : "Reroll", "otro reroll", () => {
      jugador.reroll = true;
      sacar(i);
    });
    otra.disabled = jugador.reroll || !otros(i).length;
    botones.append(boton("Jugar con este", "jugar", () => { mesa.turno++; guardar(); }), otra);
  } else {
    hueco.append(dorso(), dorso(), dorso());
    botones.append(boton("Barajar", "barajar", () => sacar(i)));
  }
  botones.append(boton("Atrás", "suave editar", editar));
  turno.replaceChildren(...partes, botones);
}

function pintarFinal() {
  const resumen = crear("ul", { className: "jugadores" }, ...mesa.jugadores.map((j, i) => {
    const sale = carta(j.elegido);
    const nodo = crear("li", { className: "jugador" }, crear("h3", { textContent: quien(i) }), naipe(sale),
      crear("strong", { textContent: sale.nombre }));
    if (j.elegido.de !== i) nodo.append(crear("small", { textContent: `Del mazo de ${quien(j.elegido.de)}` }));
    return nodo;
  }));
  final.replaceChildren(
    crear("h2", { textContent: "¡A jugar!" }),
    resumen,
    crear("div", { className: "mandos" },
      boton("Repetir sorteo", "repetir", empezar),
      boton("Cambiar la mesa", "otro editar", editar),
      boton("Borrar la mesa", "suave vaciar", vaciar)),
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
    titulo: "¿Borrar la mesa?",
    texto: "Se quitarán todos los jugadores y sus comandantes.",
    si: "Borrar",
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
}

for (let n = 1; n <= MAXIMO; n++) {
  cuantos.append(boton(String(n), "suave", () => {
    while (mesa.jugadores.length < n) mesa.jugadores.push({ nombre: "", comandantes: [], elegido: null, reroll: false });
    mesa.jugadores.length = n;
    guardar();
  }));
}

preparar.querySelector(".modo").addEventListener("change", (e) => { mesa.modo = e.target.value; guardar(); });

preparar.querySelector(".sortear").addEventListener("click", () => {
  const total = mesa.jugadores.reduce((suma, j) => suma + j.comandantes.length, 0);
  const falta = mesa.modo === "todos"
    ? total < mesa.jugadores.length && "Hace falta al menos un comandante por jugador."
    : mesa.jugadores.some((j) => !j.comandantes.length) && "Cada jugador necesita algún comandante.";
  if (!falta) return empezar();
  aviso.textContent = falta;
  aviso.hidden = false;
});

preparar.querySelector(".vaciar").addEventListener("click", vaciar);

pintar();
