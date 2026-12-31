// Página de favoritos: la lista sale del dispositivo, que con cuenta es una copia de ella.
(() => {
  const rejilla = document.querySelector(".guardados");
  const vacio = document.querySelector(".sin-favoritos");
  const cuenta = document.querySelector(".total");
  const porque = document.querySelector(".porque");
  const FILAS = 3;
  const POR_FILA = 6;

  function crear(etiqueta, propiedades = {}, ...hijos) {
    const nodo = Object.assign(document.createElement(etiqueta), propiedades);
    nodo.append(...hijos);
    return nodo;
  }

  function carta(c) {
    const enlace = (className, ...hijos) => {
      const a = crear("a", { className }, ...hijos);
      a.href = `${Idioma.raiz}/comandante?carta=${encodeURIComponent(c.id)}`;
      return a;
    };
    const nodo = crear("div", { className: "carta" });
    const rotulo = enlace("rotulo", crear("strong", { textContent: c.nombre }));
    if (c.imagen) {
      const lamina = enlace("lamina-carta", crear("img", { src: c.imagen, alt: "", loading: "lazy", width: 488, height: 680 }));
      lamina.setAttribute("aria-label", c.nombre);
      rotulo.tabIndex = -1;
      nodo.append(lamina);
    }
    nodo.append(rotulo);
    nodo.dataset.id = c.id;
    nodo.dataset.url = c.url ?? "";
    // Los de «Porque te ha gustado» ya traen sus artes; los guardados los piden.
    if (c.artes) nodo.dataset.artes = JSON.stringify(c.artes);
    else nodo.dataset.pedirArtes = "";
    return nodo;
  }

  // Mismo aspecto que un resultado, para que el corazón funcione igual.
  function articulo(cartas, coincide = []) {
    const corazon = crear("button", { type: "button", className: "corazon" });
    const parecidos = crear("a", { className: "ver-parecidos", textContent: Idioma.t("Parecidos") });
    parecidos.href = `${Idioma.raiz}/parecidos?carta=` + cartas.map((c) => c.id).join(",");
    const nodo = crear("article", { className: cartas.length === 2 ? "pareja" : "" }, ...cartas.map(carta),
      crear("div", { className: "enlaces" }, corazon, parecidos));
    if (coincide.length) {
      nodo.append(crear("p", { className: "motivos" }, crear("b", { textContent: Idioma.t("Coincide en: ") }), coincide.join(" · ")));
    }
    nodo.dataset.clave = Favoritos.clave(cartas);
    return nodo;
  }

  function listar() {
    const favoritos = Favoritos.lista();
    const claves = favoritos.map((f) => Favoritos.clave(f.cartas));
    // Tras cerrar la sesión, que nadie crea que los ha perdido.
    const alSalir = document.querySelector(".al-salir");
    const salio = Boolean(alSalir && !favoritos.length && window.Guardado?.haSalido());
    if (alSalir) alSalir.hidden = !salio;
    vacio.hidden = favoritos.length > 0 || salio;
    cuenta.textContent = favoritos.length ? `(${favoritos.length})` : "";
    const puestos = [...rejilla.children].map((a) => a.dataset.clave);
    if (puestos.join(" ") === claves.join(" ")) return;
    const conFoco = rejilla.contains(document.activeElement);
    const hechos = new Map([...rejilla.children].map((a) => [a.dataset.clave, a]));
    rejilla.replaceChildren(...favoritos.map((f, i) => hechos.get(claves[i]) ?? articulo(f.cartas)));
    Favoritos.pintar();
    // Al quitar uno, el teclado sigue en «Deshacer».
    if (conFoco) setTimeout(() => document.querySelector(".aviso-favoritos button")?.focus());
  }

  async function pedir(cartas) {
    try {
      const respuesta = await fetch(`/api/parecidos?lang=${Idioma.actual}&carta=` + cartas.map((c) => c.id).join(","));
      return respuesta.ok ? (await respuesta.json()).parecidos : [];
    } catch {
      return [];
    }
  }

  // «Porque te ha gustado»: una fila por cada uno de los últimos, sin repetir cartas.
  let pedidas = false;
  async function recomendar() {
    const favoritos = Favoritos.lista();
    if (pedidas || !favoritos.length) return;
    pedidas = true;
    const ultimos = favoritos.slice(0, FILAS);
    const respuestas = await Promise.all(ultimos.map((f) => pedir(f.cartas)));
    const vistas = new Set(Favoritos.lista().flatMap((f) => f.cartas.map((c) => c.id)));
    ultimos.forEach(({ cartas }, i) => {
      const nuevas = respuestas[i].filter((p) => !vistas.has(p.carta.oracle_id)).slice(0, POR_FILA);
      if (!nuevas.length) return;
      nuevas.forEach((p) => vistas.add(p.carta.oracle_id));
      const fila = crear("section", {},
        crear("h2", { className: "portadilla", textContent: Idioma.t("Porque te ha gustado {carta}", { carta: Favoritos.nombre(cartas) }) }),
        crear("div", { className: "cartas guardados" }, ...nuevas.map(({ carta: c, coincide }) =>
          articulo([{ id: c.oracle_id, nombre: c.nombre_en, imagen: c.imagen, url: c.url_scryfall, artes: c.artes }], coincide))));
      fila.dataset.clave = Favoritos.clave(cartas);
      porque.append(fila);
    });
    Favoritos.pintar();
  }

  function actualizar() {
    listar();
    // La fila se esconde si quitas su favorito, y vuelve con «Deshacer».
    const claves = new Set(Favoritos.lista().map((f) => Favoritos.clave(f.cartas)));
    for (const fila of porque.children) fila.hidden = !claves.has(fila.dataset.clave);
    recomendar();
  }

  if (!Favoritos.disponible) vacio.querySelector("p").textContent = Idioma.t("Este navegador no deja guardar favoritos.");
  document.addEventListener("favoritos", actualizar);
  document.addEventListener("DOMContentLoaded", actualizar);
})();
