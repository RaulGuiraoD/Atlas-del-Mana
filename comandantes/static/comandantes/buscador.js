// Mejoras sobre el formulario; sin JavaScript sigue funcionando.
const vista = document.getElementById("vista");

function marcadas(nombre) {
  return [...document.querySelectorAll(`input[name="${nombre}"]:checked`)].map((c) => c.value);
}

// «Me da igual» y «Incoloro» no se mezclan con el resto.
function excluir(casilla) {
  if (!casilla.checked || casilla.type !== "checkbox") return;
  const sola = (v) => v === "any" || v === "C";
  for (const otra of document.getElementsByName(casilla.name)) {
    if (otra !== casilla && (sola(casilla.value) || sola(otra.value))) otra.checked = false;
  }
}

function pintarColores() {
  const datos = document.getElementById("nombres-colores");
  if (!datos) return;
  const nombres = JSON.parse(datos.textContent);
  const elegidos = marcadas("colores");
  const letras = [..."WUBRG"].filter((c) => elegidos.includes(c));
  let nombre = Idioma.t("Elige tus colores");
  if (elegidos.includes("any")) nombre = Idioma.t("Me da igual");
  else if (elegidos.includes("C")) nombre = nombres[""];
  else if (letras.length) nombre = nombres[letras.join("")];
  const texto = document.querySelector(".nombre-colores");
  if (texto.textContent !== nombre) {
    texto.textContent = nombre;
    texto.classList.remove("aparece");
    void texto.offsetWidth; // reinicia la animación
    texto.classList.add("aparece");
  }
  for (const lazo of document.querySelectorAll(".lazos [data-par]")) {
    lazo.classList.toggle("activa", [...lazo.dataset.par].every((c) => letras.includes(c)));
  }
}

// Al asignar un maná: una onda y chispas de su color.
function invocar(casilla) {
  if (!casilla.checked || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const pentagono = casilla.closest(".pentagono");
  const colores = casilla.value === "any" ? [..."WUBRG"] : [casilla.value];
  const chispas = casilla.value === "any" ? 4 : 12;
  for (const color of colores) {
    const efecto = document.createElement("i");
    efecto.className = `invocacion ${color}`;
    efecto.setAttribute("aria-hidden", "true");
    for (let n = 0; n < chispas; n++) {
      const chispa = document.createElement("b");
      chispa.style.setProperty("--giro", `${(360 / chispas) * n + Math.random() * 20}deg`);
      chispa.style.setProperty("--lejos", `${3.5 + Math.random() * 2.5}rem`);
      efecto.append(chispa);
    }
    pentagono.append(efecto);
    setTimeout(() => efecto.remove(), 1000);
  }
}

const sinTildes = (t) => t.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

// Estilos: láminas que se pasan, buscador y lo elegido siempre a la vista.
function laminas() {
  const zona = document.querySelector(".estilos");
  if (!zona) return;
  const rejilla = zona.querySelector(".laminas");
  const opciones = [...rejilla.children];
  const filtrar = zona.querySelector(".filtrar");
  const hojear = zona.querySelector(".hojear");
  const [antes, despues] = hojear.querySelectorAll(".flecha");
  const elegidos = zona.querySelector(".elegidos");
  let pagina = 0;

  function mostrar() {
    const columnas = getComputedStyle(rejilla).gridTemplateColumns.split(" ").length;
    // Si caben pocas líneas, dos filas para que no se corten.
    const letra = parseFloat(getComputedStyle(document.documentElement).fontSize);
    const ancha = window.matchMedia("(min-width: 900px)").matches;
    const filas = ancha && window.innerHeight / letra < 56 ? 2 : 3;
    const porPagina = Math.max(6, columnas * filas);
    const buscado = sinTildes(filtrar.value);
    const validas = opciones.filter((o) => sinTildes(o.textContent).includes(buscado));
    const total = Math.max(1, Math.ceil(validas.length / porPagina));
    pagina = Math.min(Math.max(pagina, 0), total - 1);
    const visibles = new Set(validas.slice(pagina * porPagina, (pagina + 1) * porPagina));
    opciones.forEach((o) => (o.hidden = !visibles.has(o)));
    zona.querySelector(".sin-estilos").hidden = validas.length > 0;
    hojear.hidden = total === 1;
    hojear.querySelector(".cuenta").textContent = Idioma.t("{n} de {total}", { n: pagina + 1, total });
    antes.disabled = pagina === 0;
    despues.disabled = pagina === total - 1;
    rejilla.classList.toggle("arrastrable", total > 1);
  }

  function pasar(paso) {
    const anterior = pagina;
    pagina += paso;
    mostrar();
    if (pagina === anterior) return;
    rejilla.classList.remove("pasa", "atras");
    void rejilla.offsetWidth; // reinicia la animación
    rejilla.classList.add("pasa");
    rejilla.classList.toggle("atras", paso < 0);
  }

  // Arrastrar con el ratón o el dedo pasa de página.
  let origen = null;
  let arrastrado = false;
  rejilla.addEventListener("pointerdown", (e) => {
    arrastrado = false;
    if (e.button !== 0 || !rejilla.classList.contains("arrastrable")) return;
    origen = e.clientX;
  });
  window.addEventListener("pointermove", (e) => {
    if (origen === null) return;
    const dx = e.clientX - origen;
    if (Math.abs(dx) > 5) arrastrado = true;
    if (!arrastrado) return;
    rejilla.classList.add("arrastrando");
    rejilla.style.transform = `translateX(${dx}px)`;
  });
  function soltar(e) {
    if (origen === null) return;
    const dx = e.clientX - origen;
    origen = null;
    rejilla.classList.remove("arrastrando");
    rejilla.style.transform = "";
    if (e.type === "pointerup" && Math.abs(dx) > 60) pasar(dx < 0 ? 1 : -1);
  }
  window.addEventListener("pointerup", soltar);
  window.addEventListener("pointercancel", soltar);
  // Soltar después de arrastrar no marca nada.
  rejilla.addEventListener("click", (e) => {
    if (arrastrado) e.preventDefault();
    arrastrado = false;
  }, true);

  function resumir() {
    const nombres = opciones.filter((o) => o.querySelector("input").checked)
      .map((o) => o.querySelector("span").firstChild.textContent.trim());
    elegidos.hidden = !nombres.length;
    elegidos.textContent = Idioma.t("Elegido: {estilos}", { estilos: nombres.join(", ") });
  }

  zona.querySelector(".buscar-estilo").hidden = false;
  filtrar.addEventListener("input", () => { pagina = 0; mostrar(); });
  filtrar.addEventListener("keydown", (e) => e.key === "Enter" && e.preventDefault());
  for (const flecha of [antes, despues]) {
    flecha.addEventListener("click", () => pasar(Number(flecha.dataset.paso)));
  }
  // Después de que se apliquen las exclusiones del formulario.
  zona.addEventListener("change", () => setTimeout(resumir));
  new ResizeObserver(mostrar).observe(zona);
  mostrar();
  resumir();
}

// Carruseles: flechas, arrastre con el ratón y buscador en las listas largas.
function carruseles() {
  for (const carrusel of document.querySelectorAll(".carrusel")) {
    const pista = carrusel.querySelector(".pista");
    for (const flecha of carrusel.querySelectorAll(".flecha")) {
      flecha.addEventListener("click", () =>
        pista.scrollBy({ left: flecha.dataset.paso * pista.clientWidth * 0.85, behavior: "smooth" }));
    }
    let origen = null;
    let arrastrado = false;
    pista.addEventListener("pointerdown", (e) => {
      if (e.pointerType !== "mouse" || e.button !== 0) return;
      origen = { x: e.clientX, scroll: pista.scrollLeft };
      arrastrado = false;
    });
    window.addEventListener("pointermove", (e) => {
      if (!origen) return;
      if (Math.abs(e.clientX - origen.x) > 5) arrastrado = true;
      if (arrastrado) pista.scrollLeft = origen.scroll - (e.clientX - origen.x);
    });
    window.addEventListener("pointerup", () => (origen = null));
    // Soltar después de arrastrar no marca nada.
    pista.addEventListener("click", (e) => {
      if (arrastrado) e.preventDefault();
      arrastrado = false;
    }, true);

    const filtrar = carrusel.querySelector(".filtrar");
    if (!filtrar) continue;
    filtrar.hidden = false;
    filtrar.addEventListener("input", () => {
      for (const opcion of pista.children) {
        opcion.hidden = !sinTildes(opcion.textContent).includes(sinTildes(filtrar.value));
      }
      pista.scrollLeft = 0;
    });
    filtrar.addEventListener("keydown", (e) => e.key === "Enter" && e.preventDefault());
  }
}

const sinMarcar = () => [...document.querySelectorAll("[data-obligatorio]")]
  .filter((grupo) => !marcadas(grupo.dataset.obligatorio).length);

// Lo que falta se queda en rojo hasta que se marque algo.
function senalar(grupos) {
  for (const grupo of grupos) grupo.classList.add("falta");
  decirFaltan();
  grupos[0].scrollIntoView({ block: "nearest", behavior: "smooth" });
}

// Sobre los botones, qué falta. «El resto me da igual» solo si ya hay algo elegido.
function decirFaltan() {
  const linea = document.querySelector(".pendiente");
  const grupos = [...document.querySelectorAll(".falta")];
  linea.hidden = !grupos.length;
  linea.querySelector(".resto").hidden = !document.querySelector(".libro input:checked");
  const nombres = grupos.map((g) => g.querySelector("legend").firstChild.textContent.trim());
  const texto = Idioma.t("Te falta marcar: {filtros}.", { filtros: nombres.join(", ") });
  const aviso = linea.querySelector("[role=alert]");
  if (grupos.length && aviso.textContent !== texto) aviso.textContent = texto;
}

// Marca «Me da igual» en lo que falta y busca.
function darIgual() {
  for (const grupo of sinMarcar()) {
    const casilla = grupo.querySelector('input[value="any"]');
    casilla.checked = true;
    casilla.dispatchEvent(new Event("change", { bubbles: true }));
  }
  document.querySelector(".libro").requestSubmit();
}

// Cuántas opciones hay marcadas en cada filtro plegado.
function contar() {
  for (const filtro of document.querySelectorAll(".filtros details")) {
    const total = filtro.querySelectorAll("input:checked").length;
    const titulo = filtro.querySelector("summary");
    let cuenta = titulo.querySelector(".marcadas");
    if (!cuenta) {
      cuenta = Object.assign(document.createElement("span"), { className: "marcadas" });
      titulo.append(cuenta);
    }
    cuenta.hidden = !total;
    cuenta.textContent = total;
    cuenta.setAttribute("aria-label", Idioma.t("{n} marcadas", { n: total }));
  }
}

// Buscar: los colores se juntan mientras llegan las cartas.
async function buscar(evento) {
  evento.preventDefault();
  const pendientes = evento.submitter?.name === "sorpresa" ? [] : sinMarcar();
  if (pendientes.length) return senalar(pendientes);
  const url = `${Idioma.raiz}/?` + new URLSearchParams(new FormData(evento.target, evento.submitter));
  const carga = document.querySelector(".carga");
  carga.classList.add("activa");
  try {
    const minimo = new Promise((ok) => setTimeout(ok, 1400));
    const [respuesta] = await Promise.all([fetch(url), minimo]);
    if (!respuesta.ok) throw new Error(respuesta.status);
    const pagina = new DOMParser().parseFromString(await respuesta.text(), "text/html");
    vista.replaceChildren(...pagina.getElementById("vista").children);
    history.pushState(null, "", url);
    window.scrollTo(0, 0);
    preparar();
    document.dispatchEvent(new Event("resultados")); // corazones de lo que acaba de llegar
    const titulo = vista.querySelector("h2");
    titulo.tabIndex = -1;
    titulo.focus({ preventScroll: true }); // el lector de pantalla sigue por aquí
  } catch {
    location.assign(url); // que el navegador muestre lo que haya pasado
  } finally {
    carga.classList.remove("activa");
  }
}

function preparar() {
  const formulario = document.querySelector(".libro");
  document.body.classList.toggle("fija", Boolean(formulario));
  if (!formulario) return;
  formulario.querySelector(".resto").addEventListener("click", darIgual);
  formulario.addEventListener("change", (e) => {
    excluir(e.target);
    pintarColores();
    contar();
    if (e.target.name === "colores" && e.isTrusted) invocar(e.target);
    const grupo = e.target.closest("[data-obligatorio]");
    if (grupo && marcadas(grupo.dataset.obligatorio).length) grupo.classList.remove("falta");
    decirFaltan();
  });
  formulario.addEventListener("submit", buscar);
  decirFaltan();
  pintarColores();
  contar();
  carruseles();
  laminas();
}

// Cartas de dos caras.
vista.addEventListener("click", (e) => {
  const boton = e.target.closest(".girar");
  if (!boton) return;
  const girada = boton.closest(".carta").classList.toggle("girada");
  boton.setAttribute("aria-pressed", girada);
});

// Compartir: hoja del móvil o enlace al portapapeles. Sin JavaScript es un enlace normal.
vista.addEventListener("click", async (e) => {
  const boton = e.target.closest(".compartir");
  if (!boton) return;
  e.preventDefault();
  const url = new URL(boton.getAttribute("href"), location.origin + "/").href;
  try {
    if (navigator.share && matchMedia("(pointer: coarse)").matches) {
      await navigator.share({ title: document.title, url });
    } else {
      await navigator.clipboard.writeText(url);
      boton.textContent = Idioma.t("Enlace copiado");
      setTimeout(() => (boton.textContent = Idioma.t("Compartir")), 2000);
    }
  } catch (error) {
    if (error.name !== "AbortError") location.assign(url);
  }
});

window.addEventListener("popstate", () => location.reload());
preparar();
