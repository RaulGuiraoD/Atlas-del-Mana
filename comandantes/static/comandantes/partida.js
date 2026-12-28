// Partida al azar: todo ocurre en el dispositivo; solo se consultan los nombres.
const CLAVE = "atlas-mesa";
const MAXIMO = 8;
const preparar = document.querySelector(".preparar");
const turno = document.querySelector(".turno");
const final = document.querySelector(".final");
const lista = document.querySelector(".jugadores");
const cuantos = document.querySelector(".cuantos");
const aviso = preparar.querySelector(".aviso");
const sugerencias = document.getElementById("sugerencias");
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

let espera;
function sugerir(texto) {
  clearTimeout(espera);
  if (texto.length < 3) return;
  espera = setTimeout(async () => {
    const cartas = await consultar(texto);
    sugerencias.replaceChildren(...cartas.map((c) => crear("option", { value: c.nombre })));
  }, 300);
}

// Si el texto vale para varias cartas, las devuelve para que se elija.
async function anadir(jugador, texto) {
  let carta = conocidas.get(limpio(texto));
  if (!carta) {
    const cartas = await consultar(texto);
    carta = conocidas.get(limpio(texto));
    if (!carta && cartas.length > 1) return cartas;
    carta ??= cartas[0];
  }
  apuntar(jugador, texto, carta);
}

function apuntar(jugador, texto, carta) {
  // Lo que no esté en el catálogo (una pareja, por ejemplo) entra tal cual.
  const nuevo = carta ? { nombre: carta.nombre, imagen: carta.imagen, url: carta.url_scryfall } : { nombre: texto };
  if (jugador.comandantes.length >= 20 || jugador.comandantes.some((c) => c.nombre === nuevo.nombre)) return;
  jugador.comandantes.push(nuevo);
  guardar();
}

// La carta como imagen; si no la tenemos, su nombre.
function naipe(carta) {
  if (!carta.imagen) return crear("span", { className: "naipe sin-imagen", textContent: carta.nombre });
  return crear("img", { className: "naipe", src: carta.imagen, alt: carta.nombre, width: 488, height: 680 });
}

function ficha(jugador, i) {
  const nombre = crear("input", { className: "nombre", value: jugador.nombre, maxLength: 30, placeholder: `Jugador ${i + 1}` });
  nombre.setAttribute("aria-label", `Nombre del jugador ${i + 1}`);
  nombre.addEventListener("change", () => { jugador.nombre = nombre.value.trim(); guardar(); });
  const suyos = crear("ul", { className: "traidos" }, ...jugador.comandantes.map((c, n) => {
    const quitar = crear("button", { type: "button", className: "quitar", textContent: "×" });
    quitar.setAttribute("aria-label", `Quitar ${c.nombre}`);
    quitar.addEventListener("click", () => { jugador.comandantes.splice(n, 1); guardar(); });
    return crear("li", {}, naipe(c), quitar);
  }));
  const campo = crear("input", { maxLength: 100, required: true, placeholder: "Comandante que ha traído" });
  campo.setAttribute("list", "sugerencias");
  campo.setAttribute("aria-label", `Comandante de ${quien(i)}`);
  campo.addEventListener("input", () => sugerir(campo.value));
  const formulario = crear("form", { className: "traer" }, campo,
    crear("button", { className: "boton otro", textContent: "Añadir" }));
  formulario.addEventListener("submit", async (e) => {
    e.preventDefault();
    const texto = campo.value.trim();
    if (!texto) return;
    campo.value = "";
    formulario.parentElement.querySelector(".cual")?.remove();
    const varias = await anadir(jugador, texto);
    if (!varias) return lista.children[i]?.querySelector(".traer input")?.focus();
    const opciones = varias.map((c) => boton(c.nombre, "suave", () => apuntar(jugador, texto, c)));
    formulario.after(crear("div", { className: "cual" }, crear("p", { textContent: "¿Cuál es?" }), ...opciones));
  });
  return crear("li", { className: "jugador" }, nombre, suyos, formulario);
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

// Las cartas pasan cada vez más despacio hasta que se queda la elegida.
async function barajar(hueco, posibles) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  hueco.classList.add("barajando");
  for (let paso = 0; paso < 18; paso++) {
    hueco.replaceChildren(naipe(carta(posibles[paso % posibles.length])));
    await new Promise((listo) => setTimeout(listo, 60 + paso * paso * 0.7));
  }
  hueco.classList.remove("barajando");
}

async function sacar(i) {
  const jugador = mesa.jugadores[i];
  const posibles = mazos(i);
  jugador.elegido = azar(otros(i));
  // Se guarda antes de la animación: recargar no sirve de reroll.
  try { localStorage.setItem(CLAVE, JSON.stringify(mesa)); } catch {}
  const hueco = turno.querySelector(".mazo");
  for (const b of turno.querySelectorAll("button")) b.disabled = true;
  turno.querySelector(".elegido")?.remove();
  await barajar(hueco, posibles);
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
    hueco.append(crear("span", { className: "naipe dorso-mazo" }));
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

function vaciar() {
  if (!confirm("¿Borrar jugadores y comandantes?")) return;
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
