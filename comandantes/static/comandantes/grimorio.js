// Grimorios: el aspecto de la web. Se carga sin defer para poner los colores antes de pintar.
(() => {
  const CLAVE = "atlas-grimorio";
  const QUIETO = "atlas-fondo-quieto";
  const LIBROS = ["atlas", "maldito", "abisal", "feerico", "estelar", "draconico"];
  const raiz = document.documentElement;
  const quieto = matchMedia("(prefers-reduced-motion: reduce)");

  function guardado() {
    try {
      const libro = localStorage.getItem(CLAVE);
      return LIBROS.includes(libro) ? libro : "atlas";
    } catch {
      return "atlas";
    }
  }
  const actual = () => raiz.dataset.grimorio || "atlas";

  function poner(libro) {
    if (libro === "atlas") delete raiz.dataset.grimorio;
    else raiz.dataset.grimorio = libro;
    for (const lomo of document.querySelectorAll(".lomo")) lomo.setAttribute("aria-pressed", lomo.dataset.libro === libro);
  }
  const parar = (si) => { if (si) raiz.dataset.quieto = ""; else delete raiz.dataset.quieto; };
  poner(guardado());
  try { parar(localStorage.getItem(QUIETO) === "1"); } catch { /* en movimiento */ }
  addEventListener("pageshow", (e) => e.persisted && poner(guardado()));
  addEventListener("storage", (e) => (e.key === CLAVE || e.key === null) && poner(guardado()));

  // Cambio de libro: se cierra, gira hasta enseñar el lomo, cambia de piel, vuelve y se abre.
  const HOJAS = 5;
  function crear(etiqueta, clase, dentro = []) {
    const pieza = document.createElement(etiqueta);
    pieza.className = clase;
    pieza.append(...dentro);
    return pieza;
  }
  function vestir(tomo, libro) {
    const lomo = document.querySelector(`.lomo[data-libro="${libro}"]`);
    tomo.dataset.libro = libro;
    tomo.querySelector(".piel").replaceChildren(...[...lomo.children].map((hijo) => hijo.cloneNode(true)));
  }
  async function cambiar(libro) {
    try { localStorage.setItem(CLAVE, libro); } catch { /* sin permiso, dura lo que la página */ }
    if (quieto.matches || !document.body.animate) return poner(libro);

    const tapa = crear("div", "tapa", [crear("div", "cara piel"), crear("div", "cara papel vuelta")]);
    const hojas = Array.from({ length: HOJAS }, () => crear("div", "hoja", [crear("div", "cara papel"), crear("div", "cara papel vuelta")]));
    const fondo = crear("div", "fondo-tomo", [crear("div", "cara papel")]);
    const tomo = crear("div", "volumen", [crear("div", "canto"), fondo, ...hojas, tapa]);
    const mesa = crear("div", "mesa");
    const pase = crear("div", "pase", [mesa, tomo]);
    pase.setAttribute("aria-hidden", "true");
    vestir(tomo, actual());
    document.body.append(pase);

    const ancho = Math.min(innerWidth * 0.62, innerHeight * 0.46, 380);
    const abierto = { width: `${innerWidth}px`, height: `${innerHeight}px`, transform: "none" };
    const cerrado = { width: `${ancho * 2}px`, height: `${ancho * 1.42}px`, transform: `translateX(${-ancho / 2}px)` };
    const lomo = { ...cerrado, transform: `translateX(${-ancho / 2}px) rotateY(78deg)` };
    const mover = (pieza, pasos, duration, easing = "cubic-bezier(.6, 0, .25, 1)", delay = 0) =>
      pieza.animate(pasos, { duration, easing, delay, fill: "both" }).finished;
    const canto = parseFloat(getComputedStyle(tomo.firstChild).width);
    const alto = (n) => canto * ((n + 1) / (HOJAS + 1) - 0.5); // sitio de cada hoja en el grosor
    const girar = (pieza, z, de, a, duration, delay) =>
      mover(pieza, [de, a].map((g) => ({ transform: `translateZ(${z}px) rotateY(${g}deg)` })), duration, undefined, delay);
    fondo.style.transform = `translateZ(${-canto / 2}px)`;

    async function secuencia() {
      const colocar = [...hojas.map((h, n) => girar(h, alto(n), -180, -180, 1, 0)), girar(tapa, canto / 2, -180, -180, 1, 0)];
      await Promise.all([mover(pase, [{ opacity: 0 }, { opacity: 1 }], 170, "ease-out"), ...colocar]);
      // Las hojas van por delante de la tapa, como al cerrar un libro de verdad.
      await Promise.all([
        mover(tomo, [abierto, cerrado], 700),
        ...hojas.map((h, n) => girar(h, alto(n), -180, 0, 500, n * 35)),
        girar(tapa, canto / 2, -180, 0, 540, 180),
      ]);
      await mover(tomo, [cerrado, lomo], 340, "cubic-bezier(.5, 0, .8, .6)");
      vestir(tomo, libro);
      poner(libro);
      await new Promise((listo) => setTimeout(listo, 90));
      await mover(tomo, [lomo, cerrado], 360, "cubic-bezier(.2, .5, .3, 1)");
      await Promise.all([
        mover(tomo, [cerrado, abierto], 700),
        girar(tapa, canto / 2, 0, -180, 600, 40),
        ...hojas.map((h, n) => girar(h, alto(n), 0, -180, 460, 80 + (HOJAS - n) * 35)),
      ]);
      await mover(pase, [{ opacity: 1 }, { opacity: 0 }], 260, "ease-in");
    }
    // Un clic o una tecla la saltan.
    const saltar = new Promise((listo) => {
      pase.addEventListener("click", listo, { once: true });
      addEventListener("keydown", listo, { once: true });
    });
    try {
      await Promise.race([secuencia(), saltar]);
    } finally {
      poner(libro);
      pase.remove();
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    const abrir = document.querySelector("[data-abre-estanteria]");
    const estanteria = document.querySelector(".estanteria");
    if (!abrir || !estanteria?.showModal) return;
    const frase = estanteria.querySelector(".frase");
    const lomos = [...estanteria.querySelectorAll(".lomo")];
    const elegido = () => lomos.find((lomo) => lomo.dataset.libro === actual());
    const contar = (lomo) => { frase.textContent = lomo.dataset.frase; };

    poner(actual());
    abrir.hidden = false;
    abrir.addEventListener("click", () => {
      contar(elegido());
      estanteria.showModal();
      elegido().focus();
    });
    for (const lomo of lomos) {
      lomo.addEventListener("pointerenter", () => contar(lomo));
      lomo.addEventListener("focus", () => contar(lomo));
      lomo.addEventListener("click", () => {
        estanteria.close();
        if (lomo.dataset.libro !== actual() && !document.querySelector(".pase")) cambiar(lomo.dataset.libro);
      });
    }
    estanteria.querySelector(".cierra-estanteria").addEventListener("click", () => estanteria.close());
    // Pulsar fuera también la cierra.
    estanteria.addEventListener("click", (e) => e.target === estanteria && estanteria.close());
    const vivo = estanteria.querySelector(".fondo-vivo");
    vivo.checked = !("quieto" in raiz.dataset);
    vivo.addEventListener("change", () => {
      parar(!vivo.checked);
      try { localStorage.setItem(QUIETO, vivo.checked ? "0" : "1"); } catch { /* dura lo que la página */ }
    });
  });
})();
