// Partida al azar: todo ocurre en el dispositivo; solo se consultan los nombres.
const CLAVE = "atlas-partida";
const lista = document.querySelector(".jugadores");
const sortear = document.querySelector(".sortear");
const aviso = document.querySelector("main > p.aviso");
const sugerencias = document.getElementById("sugerencias");
const conocidas = new Map();
let mesa = leer();

function leer() {
  try {
    const guardada = JSON.parse(localStorage.getItem(CLAVE));
    if (Array.isArray(guardada?.jugadores)) return guardada;
  } catch {}
  return { jugadores: [] };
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
const sorteada = () => mesa.jugadores.some((j) => j.elegido != null);

async function consultar(texto) {
  try {
    const respuesta = await fetch("/api/nombres?" + new URLSearchParams({ q: texto }));
    if (!respuesta.ok) return [];
    const cartas = await respuesta.json();
    for (const c of cartas) conocidas.set(limpio(c.nombre), c);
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

async function anadir(jugador, texto) {
  if (!conocidas.has(limpio(texto))) await consultar(texto);
  const carta = conocidas.get(limpio(texto));
  // Lo que no esté en el catálogo (una pareja, por ejemplo) entra tal cual.
  const nuevo = carta ? { nombre: carta.nombre, imagen: carta.imagen, url: carta.url_scryfall } : { nombre: texto };
  if (jugador.comandantes.length >= 20 || jugador.comandantes.some((c) => c.nombre === nuevo.nombre)) return;
  jugador.comandantes.push(nuevo);
  guardar();
}

function ficha(jugador, i) {
  const nodo = crear("li", { className: "jugador" }, crear("h2", { textContent: jugador.nombre }));
  if (sorteada()) {
    const carta = jugador.comandantes[jugador.elegido];
    if (carta.imagen) {
      nodo.append(crear("a", { href: carta.url, target: "_blank", rel: "noopener" },
        crear("img", { src: carta.imagen, alt: "", width: 488, height: 680 })));
    }
    nodo.append(crear("strong", { className: "elegido", textContent: carta.nombre }));
    const otra = crear("button", { type: "button", className: "boton otro reroll",
      textContent: jugador.reroll ? "Reroll usado" : "Reroll",
      disabled: jugador.reroll || jugador.comandantes.length < 2 });
    otra.addEventListener("click", () => {
      jugador.elegido = azar([...jugador.comandantes.keys()].filter((n) => n !== jugador.elegido));
      jugador.reroll = true;
      guardar();
    });
    nodo.append(otra);
    return nodo;
  }
  const quitar = crear("button", { type: "button", className: "quitar", textContent: "×" });
  quitar.setAttribute("aria-label", `Quitar a ${jugador.nombre}`);
  quitar.addEventListener("click", () => { mesa.jugadores.splice(i, 1); guardar(); });
  const suyos = crear("ul", { className: "traidos" }, ...jugador.comandantes.map((c, n) => {
    const boton = crear("button", { type: "button", textContent: `${c.nombre} ×` });
    boton.setAttribute("aria-label", `Quitar ${c.nombre}`);
    boton.addEventListener("click", () => { jugador.comandantes.splice(n, 1); guardar(); });
    return crear("li", {}, boton);
  }));
  const campo = crear("input", { maxLength: 100, required: true, placeholder: "Comandante que ha traído" });
  campo.setAttribute("list", "sugerencias");
  campo.setAttribute("aria-label", `Comandante de ${jugador.nombre}`);
  campo.addEventListener("input", () => sugerir(campo.value));
  const formulario = crear("form", { className: "traer" }, campo,
    crear("button", { className: "boton otro", textContent: "Añadir" }));
  formulario.addEventListener("submit", async (e) => {
    e.preventDefault();
    const texto = campo.value.trim();
    if (!texto) return;
    campo.value = "";
    await anadir(jugador, texto);
    lista.children[i]?.querySelector("input")?.focus();
  });
  nodo.append(quitar, suyos, formulario);
  return nodo;
}

function pintar() {
  aviso.hidden = true;
  lista.classList.toggle("sorteo", sorteada());
  lista.replaceChildren(...mesa.jugadores.map(ficha));
  sortear.textContent = sorteada() ? "Nueva partida" : "Sortear";
  document.querySelector(".nuevo-jugador").hidden = sorteada() || mesa.jugadores.length >= 8;
}

document.querySelector(".nuevo-jugador").addEventListener("submit", (e) => {
  e.preventDefault();
  const campo = e.target.elements.jugador;
  if (!campo.value.trim()) return;
  mesa.jugadores.push({ nombre: campo.value.trim(), comandantes: [], elegido: null, reroll: false });
  campo.value = "";
  guardar();
  lista.lastElementChild.querySelector("input").focus();
});

sortear.addEventListener("click", () => {
  if (sorteada()) {
    for (const j of mesa.jugadores) Object.assign(j, { elegido: null, reroll: false });
    return guardar();
  }
  if (mesa.jugadores.length < 2 || mesa.jugadores.some((j) => !j.comandantes.length)) {
    aviso.textContent = "Hacen falta dos jugadores o más, cada uno con algún comandante.";
    aviso.hidden = false;
    return;
  }
  for (const j of mesa.jugadores) j.elegido = azar([...j.comandantes.keys()]);
  guardar();
});

document.querySelector(".vaciar").addEventListener("click", () => {
  if (!mesa.jugadores.length || !confirm("¿Borrar jugadores y comandantes?")) return;
  mesa = { jugadores: [] };
  guardar();
});

pintar();
