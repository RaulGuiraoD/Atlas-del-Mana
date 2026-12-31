// Lo que el navegador sacaría con su aspecto, con el de la web: ventanas, avisos de campo, ayudas y desplegables.
const Avisos = (() => {
  function crear(etiqueta, clase, texto = "") {
    const nodo = document.createElement(etiqueta);
    nodo.className = clase;
    nodo.textContent = texto;
    return nodo;
  }

  // Pregunta en una ventana propia. Escape o pulsar fuera es que no.
  function confirmar({ titulo, texto, si, no = Idioma.t("Cancelar"), manda = "si" }) {
    const ventana = crear("dialog", "ventana");
    const cabecera = crear("h2", "", titulo);
    const detalle = crear("p", "", texto);
    const mandos = crear("div", "mandos-ventana");
    const negar = crear("button", manda === "no" ? "boton" : "boton suave", no);
    const aceptar = crear("button", manda === "no" ? "boton suave" : "boton", si);
    cabecera.id = "titulo-ventana";
    detalle.id = "texto-ventana";
    ventana.setAttribute("aria-labelledby", cabecera.id);
    ventana.setAttribute("aria-describedby", detalle.id);
    mandos.append(negar, aceptar);
    ventana.append(cabecera, detalle, mandos);
    document.body.append(ventana);
    return new Promise((responder) => {
      negar.addEventListener("click", () => ventana.close());
      aceptar.addEventListener("click", () => ventana.close("si"));
      ventana.addEventListener("click", (e) => e.target === ventana && ventana.close());
      ventana.addEventListener("close", () => {
        ventana.remove();
        responder(ventana.returnValue === "si");
      });
      ventana.showModal();
      negar.focus();
    });
  }

  // Coloca algo flotante junto a otra cosa sin salirse de la pantalla.
  function colocar(nodo, junto, centrado = false) {
    const sitio = junto.getBoundingClientRect();
    const { offsetWidth: ancho, offsetHeight: alto } = nodo;
    const abajo = sitio.bottom + 6;
    const cabe = abajo + alto < innerHeight - 8;
    const x = centrado ? sitio.left + (sitio.width - ancho) / 2 : sitio.left;
    nodo.style.left = `${Math.max(8, Math.min(x, innerWidth - ancho - 8))}px`;
    nodo.style.top = `${cabe ? abajo : Math.max(8, sitio.top - alto - 6)}px`;
  }

  // Un solo globo para los avisos de los campos y las ayudas.
  const globo = crear("div", "globo");
  globo.id = "globo";
  let dueno = null;
  function decir(junto, texto, clase) {
    dueno = junto;
    globo.className = `globo ${clase}`;
    globo.textContent = texto;
    document.body.append(globo);
    colocar(globo, junto, clase === "ayuda");
    globo.classList.add("visible");
  }
  function callar() {
    dueno?.removeAttribute("aria-invalid");
    dueno = null;
    globo.classList.remove("visible");
  }

  function falta(campo) {
    const v = campo.validity;
    if ((v.valueMissing || v.patternMismatch) && campo.dataset.falta) return campo.dataset.falta;
    if (v.valueMissing && campo.type === "radio") return Idioma.t("Elige una opción.");
    if (v.valueMissing) return campo.type === "search" ? Idioma.t("Escribe un nombre para buscar.") : Idioma.t("Escribe el nombre de un comandante.");
    if (v.tooShort) return Idioma.t("Escribe al menos {n} letras.", { n: campo.minLength });
    return Idioma.t("Revisa este campo.");
  }
  document.addEventListener("invalid", (e) => {
    e.preventDefault();
    const primero = [...(e.target.form?.elements ?? [])].find((c) => !c.validity.valid);
    if (primero && primero !== e.target) return;
    e.target.focus();
    decir(e.target, falta(e.target), "error");
    globo.setAttribute("role", "alert");
    e.target.setAttribute("aria-invalid", "true");
  }, true);
  document.addEventListener("input", callar);
  document.addEventListener("focusout", callar);
  // Al enfocar, el móvil mueve la página: el aviso acompaña a su campo.
  addEventListener("scroll", () => (globo.matches(".error.visible") ? colocar(globo, dueno) : callar()), { capture: true, passive: true });
  addEventListener("resize", callar);

  // Ayudas (`data-pista`): con el ratón o al llegar con el teclado; en táctil no salen.
  const ayudar = (e) => {
    const nodo = e.target.closest?.("[data-pista]");
    if (!nodo || nodo === dueno) return;
    globo.removeAttribute("role");
    decir(nodo, nodo.dataset.pista, "ayuda");
  };
  document.addEventListener("pointerover", (e) => e.pointerType === "mouse" && !globo.matches(".error.visible") && ayudar(e));
  document.addEventListener("pointerout", (e) => {
    if (dueno?.matches("[data-pista]") && !dueno.contains(e.relatedTarget)) callar();
  });
  document.addEventListener("focusin", (e) => e.target.matches("[data-pista]:focus-visible") && ayudar(e));
  document.addEventListener("click", (e) => e.target.closest("[data-pista]") && callar());

  // Desplegables: el <select> sigue en el formulario; se ve un botón con su lista.
  function vestir(select, n) {
    const boton = crear("button", "selector");
    const lista = crear("ul", "opciones-selector");
    const nombre = select.closest("label")?.firstChild.textContent.trim() ?? "";
    boton.type = "button";
    lista.id = `opciones-selector-${n}`;
    lista.popover = "auto";
    lista.setAttribute("role", "listbox");
    lista.setAttribute("aria-label", nombre);
    boton.setAttribute("aria-haspopup", "listbox");
    boton.popoverTargetElement = lista;
    const opciones = [...select.options].map((opcion, i) => {
      const li = crear("li", "", opcion.textContent);
      li.setAttribute("role", "option");
      li.tabIndex = -1;
      li.addEventListener("click", (e) => { e.preventDefault(); elegir(i); });
      return li;
    });
    lista.append(...opciones);

    function pintar() {
      const actual = select.selectedIndex;
      boton.textContent = select.options[actual].textContent;
      boton.setAttribute("aria-label", `${nombre}: ${boton.textContent}`);
      opciones.forEach((li, i) => li.setAttribute("aria-selected", String(i === actual)));
    }
    function elegir(i) {
      const cambia = i !== select.selectedIndex;
      select.selectedIndex = i;
      pintar();
      lista.hidePopover();
      boton.focus();
      if (cambia) select.dispatchEvent(new Event("change", { bubbles: true }));
    }
    lista.addEventListener("toggle", (e) => {
      if (e.newState !== "open") return;
      lista.style.minWidth = `${boton.offsetWidth}px`;
      colocar(lista, boton);
      opciones[select.selectedIndex].focus({ preventScroll: true });
    });
    boton.addEventListener("keydown", (e) => {
      if (!["ArrowDown", "ArrowUp"].includes(e.key)) return;
      e.preventDefault();
      lista.showPopover();
    });
    lista.addEventListener("keydown", (e) => {
      const i = opciones.indexOf(document.activeElement);
      const ultima = opciones.length - 1;
      const destino = { ArrowDown: Math.min(i + 1, ultima), ArrowUp: Math.max(i - 1, 0), Home: 0, End: ultima }[e.key];
      if (destino !== undefined) opciones[destino].focus();
      else if (e.key === "Enter" || e.key === " ") elegir(i);
      else if (e.key === "Tab") return lista.hidePopover();
      else return;
      e.preventDefault();
    });
    addEventListener("pageshow", pintar); // el navegador puede devolver otro valor al volver atrás
    select.hidden = true;
    select.before(boton, lista);
    pintar();
  }
  let vestidos = 0;
  function desplegables() {
    if (!("popover" in HTMLElement.prototype)) return;
    for (const select of document.querySelectorAll("select:not([hidden])")) vestir(select, ++vestidos);
  }
  document.addEventListener("DOMContentLoaded", desplegables);
  document.addEventListener("resultados", desplegables);
  // Una lista abierta no sigue a la página.
  addEventListener("scroll", (e) => {
    const abierta = document.querySelector(".opciones-selector:popover-open");
    if (abierta && e.target !== abierta) abierta.hidePopover();
  }, { capture: true, passive: true });

  return { confirmar };
})();
