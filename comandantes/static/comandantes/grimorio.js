// Grimorios: el aspecto de la web. Se carga sin defer para poner los colores antes de pintar.
(() => {
  const CLAVE = "atlas-grimorio";
  const LIBROS = ["atlas", "maldito", "abisal", "feerico"];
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
  poner(guardado());
  addEventListener("pageshow", (e) => e.persisted && poner(guardado()));
  addEventListener("storage", (e) => (e.key === CLAVE || e.key === null) && poner(guardado()));

  // Las tapas del libro abierto se cierran y se abren las del nuevo.
  async function cambiar(libro) {
    try { localStorage.setItem(CLAVE, libro); } catch { /* sin permiso, dura lo que la página */ }
    if (quieto.matches || !document.body.animate) return poner(libro);
    const pase = document.createElement("div");
    pase.className = "pase";
    pase.setAttribute("aria-hidden", "true");
    const tapas = ["izquierda", "derecha"].map((lado) => {
      const tapa = document.createElement("i");
      tapa.className = lado;
      pase.append(tapa);
      return tapa;
    });
    document.body.append(pase);
    const mover = (de, a, easing) => Promise.all(tapas.map((tapa, n) => {
      const signo = n ? -1 : 1;
      return tapa.animate(
        [{ transform: `rotateY(${de * signo}deg)` }, { transform: `rotateY(${a * signo}deg)` }],
        { duration: 520, easing, fill: "forwards" },
      ).finished;
    }));
    try {
      await mover(-95, 0, "ease-in");
      poner(libro);
      await new Promise((listo) => setTimeout(listo, 220));
      await mover(0, -95, "ease-out");
    } finally {
      poner(libro);
      pase.remove();
    }
  }

  // Los ojos del Maldito miran al puntero.
  function mirar() {
    let pendiente = false;
    addEventListener("pointermove", (e) => {
      if (pendiente || actual() !== "maldito" || quieto.matches) return;
      pendiente = true;
      requestAnimationFrame(() => {
        pendiente = false;
        for (const ojo of document.querySelectorAll(".ojo")) {
          const caja = ojo.getBoundingClientRect();
          const x = e.clientX - caja.left - caja.width / 2;
          const y = e.clientY - caja.top - caja.height / 2;
          const lejos = Math.hypot(x, y) || 1;
          const fuerza = Math.min(1, lejos / 200);
          ojo.style.setProperty("--mx", `${((x / lejos) * 17 * fuerza).toFixed(1)}px`);
          ojo.style.setProperty("--my", `${((y / lejos) * 8 * fuerza).toFixed(1)}px`);
        }
      });
    }, { passive: true });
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
    mirar();
  });
})();
