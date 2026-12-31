// Artes alternativos: flechas sobre la ilustración. El elegido se recuerda en este dispositivo y, con cuenta, también en ella (guardado.js).
(() => {
  const CLAVE = "atlas-artes";
  const ID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
  const WEB = "https://cards.scryfall.io/";
  const POR_PETICION = 40;
  const vale = (url) => typeof url === "string" && url.startsWith(WEB);

  // {carta: {id, imagen, dorso}}. Lo guardado puede estar tocado: solo pasa lo que tiene buena pinta.
  let sinGuardar = {};
  function elegidos() {
    try {
      const { cartas } = JSON.parse(localStorage.getItem(CLAVE)) ?? {};
      return Object.fromEntries(Object.entries(cartas ?? sinGuardar)
        .filter(([carta, a]) => ID.test(carta) && ID.test(a?.id) && vale(a.imagen)));
    } catch {
      return sinGuardar;
    }
  }

  function elegir(carta, arte, esElDeSiempre) {
    const todos = elegidos();
    if (esElDeSiempre) delete todos[carta];
    else todos[carta] = { id: arte.id, imagen: arte.imagen, dorso: arte.dorso };
    sinGuardar = todos;
    try {
      Permisos.guardar(CLAVE, JSON.stringify({ version: 1, cartas: todos }));
    } catch { /* se ve igual, pero no se recuerda */ }
    if (Permisos.deja("aspecto")) window.Guardado?.apuntar({ tipo: "arte", carta, arte: esElDeSiempre ? null : arte.id });
  }

  const lista = (nodo) => (nodo.dataset.artes ? JSON.parse(nodo.dataset.artes) : []);
  const posicion = (nodo, artes) => Math.max(0, artes.findIndex((a) => a.id === elegidos()[nodo.dataset.id]?.id));

  // Cambia la imagen cuando la nueva ya ha llegado, para que no parpadee.
  function cambiar(img, url) {
    if (!img || !vale(url)) return;
    img.dataset.quiere = url;
    if (img.src === url) return img.classList.remove("llegando");
    img.classList.add("llegando");
    const nueva = new Image();
    nueva.onload = nueva.onerror = (e) => {
      if (img.dataset.quiere !== url) return;
      if (e.type === "load") img.src = url;
      img.classList.remove("llegando");
    };
    nueva.src = url;
  }

  function mostrar(nodo, arte) {
    const [frente, dorso] = nodo.querySelectorAll("img");
    cambiar(frente, arte.imagen);
    cambiar(dorso, arte.dorso);
  }

  function crear(etiqueta, clase, texto = "") {
    return Object.assign(document.createElement(etiqueta), { className: clase, textContent: texto });
  }

  function mandos(nodo) {
    const caja = crear("div", "artes");
    const nombre = nodo.querySelector("strong").textContent;
    caja.setAttribute("role", "group");
    caja.setAttribute("aria-label", Idioma.t("Artes de {nombre}", { nombre }));
    const [antes, despues] = [[-1, "❮", Idioma.t("Arte anterior")], [1, "❯", Idioma.t("Arte siguiente")]].map(([paso, signo, texto]) => {
      const boton = crear("button", "paso-arte", signo);
      boton.type = "button";
      boton.dataset.paso = paso;
      boton.setAttribute("aria-label", texto);
      return boton;
    });
    const deDonde = crear("span", "de-donde");
    deDonde.append(crear("span", "coleccion"), crear("span", "anio"));
    const cual = crear("span", "cual");
    for (const visto of [cual, deDonde]) visto.setAttribute("aria-hidden", "true");
    caja.append(antes, cual, deDonde, crear("span", "solo-lector"), despues);
    nodo.querySelector(".lamina-carta").after(caja);
    return caja;
  }

  function pintarCarta(nodo) {
    const artes = lista(nodo);
    if (artes.length < 2) {
      // Aún sin sus artes: basta con el recordado.
      const elegido = elegidos()[nodo.dataset.id];
      if (elegido) mostrar(nodo, elegido);
      return;
    }
    if (!nodo.querySelector(".lamina-carta")) return;
    const caja = nodo.querySelector(".artes") ?? mandos(nodo);
    const i = posicion(nodo, artes);
    const origen = `${artes[i].coleccion}, ${artes[i].anio}`;
    caja.querySelector(".cual").textContent = `${i + 1}/${artes.length}`;
    caja.querySelector(".coleccion").textContent = artes[i].coleccion;
    caja.querySelector(".anio").textContent = `, ${artes[i].anio}`;
    caja.querySelector(".cual").dataset.pista = origen;
    caja.querySelector(".solo-lector").textContent = Idioma.t("Arte {n} de {total}: {origen}", { n: i + 1, total: artes.length, origen });
    mostrar(nodo, artes[i]);
  }

  function pintar() {
    document.querySelectorAll(".carta[data-id]").forEach(pintarCarta);
    pedir();
  }

  // Los favoritos salen del dispositivo sin sus artes.
  async function pedir() {
    const nodos = [...document.querySelectorAll(".carta[data-pedir-artes]")];
    nodos.forEach((n) => delete n.dataset.pedirArtes);
    const claves = [...new Set(nodos.map((n) => n.dataset.id))];
    for (let i = 0; i < claves.length; i += POR_PETICION) {
      try {
        const respuesta = await fetch("/api/artes?cartas=" + claves.slice(i, i + POR_PETICION).join(","));
        if (!respuesta.ok) return;
        const { artes } = await respuesta.json();
        for (const nodo of nodos.filter((n) => artes[n.dataset.id])) {
          nodo.dataset.artes = JSON.stringify(artes[nodo.dataset.id]);
          pintarCarta(nodo);
        }
      } catch {
        return; // sin artes, la carta sigue ahí
      }
    }
  }

  const relojes = new WeakMap();
  document.addEventListener("click", (e) => {
    const boton = e.target.closest(".paso-arte");
    if (!boton) return;
    const nodo = boton.closest(".carta");
    const artes = lista(nodo);
    const paso = Number(boton.dataset.paso);
    const i = (posicion(nodo, artes) + paso + artes.length) % artes.length;
    const caja = boton.closest(".artes");
    caja.querySelector(".solo-lector").setAttribute("aria-live", "polite");
    caja.classList.add("recien");
    clearTimeout(relojes.get(caja));
    relojes.set(caja, setTimeout(() => caja.classList.remove("recien"), 2500));
    elegir(nodo.dataset.id, artes[i], i === 0);
    // La misma carta puede salir en varias parejas.
    for (const otra of document.querySelectorAll(".carta[data-id]")) {
      if (otra.dataset.id === nodo.dataset.id) pintarCarta(otra);
    }
    new Image().src = artes[(i + paso + artes.length) % artes.length].imagen; // el siguiente, ya listo
  });

  for (const cuando of ["DOMContentLoaded", "resultados", "favoritos"]) document.addEventListener(cuando, pintar);
  window.addEventListener("storage", (e) => { if (e.key === CLAVE || e.key === null) pintar(); });
  window.addEventListener("pageshow", (e) => { if (e.persisted) pintar(); });
})();
