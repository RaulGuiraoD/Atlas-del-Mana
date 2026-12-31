// El aviso de cookies y la ventana de Cookies y Privacidad, que enseña lo mismo que sus páginas.
(() => {
  const aviso = document.querySelector(".aviso-cookies");
  const ventana = document.querySelector(".ventana-legal");
  if (!aviso || !ventana) return;
  const cuerpo = ventana.querySelector(".cuerpo-legal");
  const pagina = document.querySelector("main .legal");
  const textos = {};
  let pedido = "";

  // En la página de cookies ya se elige: el aviso sobraría.
  const mirar = () => { aviso.hidden = pagina?.dataset.apartado === "cookies" || !Permisos.pendiente(); };

  // Los interruptores y botones llegan escondidos para quien no tiene JavaScript.
  function preparar(texto) {
    for (const nodo of texto.querySelectorAll(".interruptor, .mandos-cookies")) nodo.hidden = false;
    for (const nodo of texto.querySelectorAll(".interruptor")) nodo.checked = Permisos.deja(nodo.dataset.grupo);
  }

  function decidir(accion, texto) {
    const elegido = {};
    for (const grupo of Permisos.GRUPOS) {
      elegido[grupo] = accion === "guardar" ? texto.querySelector(`[data-grupo="${grupo}"]`).checked : accion === "aceptar";
    }
    Permisos.poner(elegido);
  }

  async function traer(enlace) {
    const { legal } = enlace.dataset;
    if (!textos[legal]) {
      const respuesta = await fetch(enlace.href);
      if (!respuesta.ok) throw new Error(respuesta.status);
      const articulo = new DOMParser().parseFromString(await respuesta.text(), "text/html").querySelector("article.legal");
      textos[legal] = document.adoptNode(articulo);
    }
    return textos[legal];
  }

  async function abrir(enlace) {
    const { legal } = enlace.dataset;
    pedido = legal;
    let texto;
    try {
      texto = await traer(enlace);
    } catch {
      location.href = enlace.href;
      return;
    }
    if (pedido !== legal) return; // se ha pulsado otro mientras llegaba
    preparar(texto);
    ventana.dataset.clave = ventana.querySelector(`.marca[data-legal="${legal}"]`).dataset.clave;
    for (const marca of ventana.querySelectorAll(".marca")) {
      if (marca.dataset.legal === legal) marca.setAttribute("aria-current", "true");
      else marca.removeAttribute("aria-current");
    }
    cuerpo.replaceChildren(texto);
    cuerpo.scrollTop = 0;
    if (!ventana.open) ventana.showModal();
    cuerpo.focus({ preventScroll: true });
  }

  document.addEventListener("click", (e) => {
    const boton = e.target.closest?.("[data-cookies]");
    if (boton) {
      const texto = boton.closest(".legal");
      decidir(boton.dataset.cookies, texto);
      if (ventana.open) ventana.close();
      else if (texto) texto.querySelector(".hecho").textContent = Idioma.t("Guardado.");
      return;
    }
    // En las páginas legales y con teclas de abrir en otra pestaña, el enlace es un enlace.
    const enlace = e.target.closest?.("a[data-legal]");
    if (!enlace || pagina || !ventana.showModal || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    abrir(enlace);
  });
  ventana.querySelector(".cierra-legal").addEventListener("click", () => ventana.close());
  ventana.addEventListener("click", (e) => e.target === ventana && ventana.close());

  document.addEventListener("permisos", () => { mirar(); if (pagina) preparar(pagina); });
  addEventListener("storage", (e) => (e.key === Permisos.CLAVE || e.key === null) && mirar());
  addEventListener("pageshow", mirar); // al volver atrás puede estar ya contestado
  if (pagina) preparar(pagina);
  mirar();
})();
