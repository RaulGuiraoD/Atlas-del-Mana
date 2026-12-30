// Elegir una carta escribiendo su nombre: lo usan la partida, las sugerencias y la página del comandante.
const conocidas = new Map();

function crear(etiqueta, propiedades = {}, ...hijos) {
  const nodo = Object.assign(document.createElement(etiqueta), propiedades);
  nodo.append(...hijos);
  return nodo;
}

const limpio = (t) => t.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().trim();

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

// La carta como imagen; si no la tenemos, su nombre.
function naipe(carta) {
  if (!carta.imagen) return crear("span", { className: "naipe sin-imagen", textContent: carta.nombre });
  return crear("img", { className: "naipe", src: carta.imagen, alt: carta.nombre, width: 488, height: 680 });
}

// Se cierra al tocar fuera. No basta con que el campo pierda el foco: en iPhone lo pierde
// al cerrar el teclado y a veces al tocar una opción, y la lista se iba sin elegir nada.
let abierto = null;
const fuera = (nodo) => abierto && !abierto.nodo.parentElement?.contains(nodo);
document.addEventListener("pointerup", (e) => {
  // Con un respiro: si la página se mueve antes del clic, se pulsa otra cosa.
  if (fuera(e.target)) setTimeout(abierto.cerrar, 150);
});
document.addEventListener("focusin", (e) => {
  if (fuera(e.target)) setTimeout(abierto.cerrar, 150);
});

// Lista bajo un campo: cada opción, con su carta en pequeño.
function desplegable(campo, id, elegir) {
  const nodo = crear("ul", { className: "opciones-carta", id, hidden: true });
  nodo.setAttribute("role", "listbox");
  campo.setAttribute("role", "combobox");
  campo.setAttribute("aria-controls", id);
  campo.setAttribute("aria-expanded", "false");
  let cartas = [];
  let marcada = -1;
  let espera;

  function mostrar(lista) {
    cartas = lista;
    marcada = -1;
    nodo.hidden = !lista.length;
    if (lista.length) abierto = { nodo, cerrar };
    else if (abierto?.nodo === nodo) abierto = null;
    campo.setAttribute("aria-expanded", String(lista.length > 0));
    nodo.replaceChildren(...lista.map((c) => {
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

  function cerrar() {
    clearTimeout(espera);
    mostrar([]);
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
    [...nodo.children].forEach((o, n) => o.setAttribute("aria-selected", String(n === marcada)));
    nodo.children[marcada].scrollIntoView({ block: "nearest" });
  });
  return { nodo, mostrar, cerrar, marcada: () => cartas[marcada] };
}
