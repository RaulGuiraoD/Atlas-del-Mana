// Grimorios: el aspecto de la web. Se carga sin defer para poner los colores antes de pintar.
(() => {
  const CLAVE = "atlas-grimorio";
  const QUIETO = "atlas-fondo-quieto";
  const LIBROS = ["atlas", "maldito", "abisal", "feerico", "estelar", "draconico"];
  const raiz = document.documentElement;
  const quieto = matchMedia("(prefers-reduced-motion: reduce)");

  // La barra del navegador del móvil, del color de la página.
  const barra = document.createElement("meta");
  barra.name = "theme-color";
  document.head.append(barra);

  function guardado() {
    try {
      const libro = localStorage.getItem(CLAVE);
      return LIBROS.includes(libro) ? libro : "atlas";
    } catch {
      return "atlas";
    }
  }
  // Con cuenta, también se guarda en ella.
  function apuntar(grimorio) {
    if (Permisos.deja("aspecto")) window.Guardado?.apuntar({ tipo: "aspecto", grimorio, quieto: "quieto" in raiz.dataset });
  }
  const actual = () => raiz.dataset.grimorio || "atlas";

  function poner(libro) {
    if (libro === "atlas") delete raiz.dataset.grimorio;
    else raiz.dataset.grimorio = libro;
    barra.content = getComputedStyle(raiz).getPropertyValue("--pergamino").trim();
    for (const lomo of document.querySelectorAll(".lomo")) lomo.setAttribute("aria-pressed", lomo.dataset.libro === libro);
  }
  const parar = (si) => { if (si) raiz.dataset.quieto = ""; else delete raiz.dataset.quieto; };
  const alGuardado = () => {
    poner(guardado());
    try { parar(localStorage.getItem(QUIETO) === "1"); } catch { /* en movimiento */ }
  };
  alGuardado();
  // Ha llegado lo de la cuenta. Sin permiso, dura lo que la página y no se toca.
  document.addEventListener("guardado", () => {
    if (!Permisos.deja("aspecto")) return;
    alGuardado();
    const vivo = document.querySelector(".fondo-vivo");
    if (vivo) vivo.checked = !("quieto" in raiz.dataset);
  });
  addEventListener("pageshow", (e) => e.persisted && poner(guardado()));
  addEventListener("storage", (e) => (e.key === CLAVE || e.key === null) && poner(guardado()));

  // Al apagar «Aspecto» se olvida lo elegido, y se ve.
  document.addEventListener("permisos", () => {
    if (Permisos.deja("aspecto")) return;
    poner("atlas");
    parar(false);
    const vivo = document.querySelector(".fondo-vivo");
    if (vivo) vivo.checked = true;
  });

  // Cada grimorio llega a su manera (pase.js). Sin WebGL, la página se pasa como una hoja (grimorios.css).
  function cambiar(libro) {
    try { Permisos.guardar(CLAVE, libro); } catch { /* sin permiso, dura lo que la página */ }
    apuntar(libro);
    if (quieto.matches) return poner(libro);
    if (window.Pase?.pasar(libro, () => poner(libro))) return;
    if (!document.startViewTransition) return poner(libro);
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
      estanteria.querySelector(".sin-recordar").hidden = Permisos.deja("aspecto");
      estanteria.showModal();
      elegido().focus();
    });
    for (const lomo of lomos) {
      const mirar = () => { contar(lomo); window.Pase?.preparar(lomo.dataset.libro); };
      lomo.addEventListener("pointerenter", mirar);
      lomo.addEventListener("focus", mirar);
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
      try { Permisos.guardar(QUIETO, vivo.checked ? "0" : "1"); } catch { /* dura lo que la página */ }
      apuntar(actual());
    });
  });
})();
