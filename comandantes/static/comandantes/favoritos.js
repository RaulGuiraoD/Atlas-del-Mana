// Favoritos: se guardan en este dispositivo y, con cuenta, también en ella (guardado.js).
const Favoritos = (() => {
  const CLAVE = "atlas-favoritos";
  const MAXIMO = 200;
  const ID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
  const deScryfall = (url, web) => (typeof url === "string" && url.startsWith(web) ? url : "");

  // Lo guardado puede estar tocado: solo pasa lo que tiene buena pinta.
  function revisar(favorito) {
    const cartas = Array.isArray(favorito?.cartas) ? favorito.cartas : [];
    if (cartas.length < 1 || cartas.length > 2) return null;
    if (!cartas.every((c) => ID.test(c?.id) && typeof c.nombre === "string")) return null;
    return {
      fecha: Number(favorito.fecha) || 0,
      cartas: cartas.map((c) => ({
        id: c.id,
        nombre: c.nombre.slice(0, 200),
        imagen: deScryfall(c.imagen, "https://cards.scryfall.io/"),
        url: deScryfall(c.url, "https://scryfall.com/"),
      })),
    };
  }

  function lista() {
    try {
      const datos = JSON.parse(localStorage.getItem(CLAVE));
      return (Array.isArray(datos?.lista) ? datos.lista : []).map(revisar).filter(Boolean).slice(0, MAXIMO);
    } catch {
      return [];
    }
  }

  function escribir(favoritos) {
    try {
      localStorage.setItem(CLAVE, JSON.stringify({ version: 1, lista: favoritos }));
    } catch {
      avisar(Idioma.t("Este navegador no deja guardar favoritos."));
    }
    pintar();
  }

  const disponible = (() => {
    try {
      localStorage.setItem("atlas-prueba", "1");
      localStorage.removeItem("atlas-prueba");
      return true;
    } catch {
      return false;
    }
  })();

  // Una pareja es la misma en cualquier orden.
  const clave = (cartas) => cartas.map((c) => c.id).sort().join(",");
  const nombre = (cartas) => cartas.map((c) => c.nombre).join(` ${Idioma.t("y")} `);
  const esta = (cartas) => lista().some((f) => clave(f.cartas) === clave(cartas));

  const apuntar = (tipo, cartas, fecha) => window.Guardado?.apuntar({ tipo, cartas: cartas.map((c) => c.id), fecha });

  function poner(cartas) {
    const actuales = lista();
    if (esta(cartas)) return true;
    if (actuales.length >= MAXIMO) {
      avisar(Idioma.t("Has llegado al máximo de {n} favoritos. Quita alguno para guardar otro.", { n: MAXIMO }));
      return false;
    }
    const fecha = Date.now();
    escribir([{ cartas, fecha }, ...actuales]);
    apuntar("anade", cartas, fecha);
    return true;
  }

  function quitar(cartas) {
    const antes = lista();
    escribir(antes.filter((f) => clave(f.cartas) !== clave(cartas)));
    apuntar("quita", cartas);
    avisar(Idioma.t("{carta}: fuera de favoritos.", { carta: nombre(cartas) }), () => {
      // Vuelve a su sitio, sin perder lo que se haya guardado entretanto.
      const quitado = antes.find((f) => clave(f.cartas) === clave(cartas));
      if (quitado && !esta(cartas)) {
        escribir([...lista(), quitado].sort((a, b) => b.fecha - a.fecha));
        apuntar("anade", cartas, quitado.fecha);
      }
      // El teclado vuelve al corazón de donde salió.
      [...document.querySelectorAll(".corazon")]
        .find((c) => clave(deArticulo(c.closest("article"))) === clave(cartas))?.focus();
    });
  }

  let reloj;
  function avisar(texto, deshacer) {
    let aviso = document.querySelector(".aviso-favoritos");
    if (!aviso) {
      aviso = Object.assign(document.createElement("div"), { className: "aviso-favoritos" });
      aviso.setAttribute("role", "status");
      document.body.append(aviso);
    }
    aviso.replaceChildren(Object.assign(document.createElement("span"), { textContent: texto }));
    if (deshacer) {
      const boton = Object.assign(document.createElement("button"), { type: "button", textContent: Idioma.t("Deshacer") });
      boton.addEventListener("click", () => { deshacer(); aviso.classList.remove("visible"); });
      aviso.append(boton);
    }
    aviso.classList.add("visible");
    clearTimeout(reloj);
    reloj = setTimeout(() => aviso.classList.remove("visible"), 8000);
  }

  // Las cartas de un resultado, leídas de la propia página.
  const deArticulo = (articulo) => [...articulo.querySelectorAll(".carta")].map((c) => ({
    id: c.dataset.id,
    nombre: c.querySelector("strong").textContent,
    imagen: c.querySelector("img")?.src ?? "",
    url: c.dataset.url ?? "",
  }));

  function pintar() {
    const guardados = lista();
    const claves = new Set(guardados.map((f) => clave(f.cartas)));
    for (const cuenta of document.querySelectorAll(".cuenta-favoritos")) {
      cuenta.hidden = !guardados.length;
      cuenta.textContent = guardados.length;
    }
    if (disponible) {
      for (const corazon of document.querySelectorAll(".corazon")) {
        const cartas = deArticulo(corazon.closest("article"));
        const marcado = claves.has(clave(cartas));
        corazon.hidden = false;
        corazon.setAttribute("aria-pressed", marcado);
        corazon.setAttribute("aria-label", Idioma.t("{carta} en favoritos", { carta: nombre(cartas) }));
        corazon.dataset.pista = marcado ? Idioma.t("Quitar de favoritos") : Idioma.t("Guardar en favoritos");
      }
    }
    document.dispatchEvent(new Event("favoritos"));
  }

  document.addEventListener("click", (e) => {
    const corazon = e.target.closest(".corazon");
    if (!corazon) return;
    const cartas = deArticulo(corazon.closest("article"));
    if (esta(cartas)) quitar(cartas);
    else if (poner(cartas)) {
      corazon.classList.add("late");
      corazon.addEventListener("animationend", () => corazon.classList.remove("late"), { once: true });
    }
  });
  // Cambios hechos en otra pestaña.
  window.addEventListener("storage", (e) => { if (e.key === CLAVE || e.key === null) pintar(); });
  window.addEventListener("pageshow", (e) => { if (e.persisted) pintar(); });
  document.addEventListener("resultados", pintar);
  document.addEventListener("guardado", pintar);
  document.addEventListener("DOMContentLoaded", pintar);

  return { lista, clave, nombre, pintar, avisar, disponible };
})();
