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

  // La página se pasa y debajo está la misma con el otro estilo (animación en grimorios.css).
  function cambiar(libro) {
    try { localStorage.setItem(CLAVE, libro); } catch { /* sin permiso, dura lo que la página */ }
    if (quieto.matches || !document.startViewTransition) return poner(libro);
    document.startViewTransition(() => poner(libro));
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
        if (lomo.dataset.libro !== actual()) cambiar(lomo.dataset.libro);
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
