// Página de favoritos: la lista sale del dispositivo.
(() => {
  const rejilla = document.querySelector(".guardados");
  const vacio = document.querySelector(".sin-favoritos");
  const cuenta = document.querySelector(".total");

  function crear(etiqueta, propiedades = {}, ...hijos) {
    const nodo = Object.assign(document.createElement(etiqueta), propiedades);
    nodo.append(...hijos);
    return nodo;
  }

  function carta(c) {
    const enlace = crear("a", { target: "_blank", rel: "noopener" });
    if (c.url) enlace.href = c.url;
    if (c.imagen) enlace.append(crear("img", { src: c.imagen, alt: "", loading: "lazy", width: 488, height: 680 }));
    enlace.append(crear("strong", { textContent: c.nombre }));
    const nodo = crear("div", { className: "carta" }, enlace);
    nodo.dataset.id = c.id;
    return nodo;
  }

  // Mismo aspecto que un resultado, para que el corazón funcione igual.
  function articulo(cartas) {
    const corazon = crear("button", { type: "button", className: "corazon" });
    const parecidos = crear("a", { className: "ver-parecidos", textContent: "Parecidos" });
    parecidos.href = "/parecidos?carta=" + cartas.map((c) => c.id).join(",");
    const nodo = crear("article", { className: cartas.length === 2 ? "pareja" : "" }, ...cartas.map(carta),
      crear("div", { className: "enlaces" }, corazon, parecidos));
    nodo.dataset.clave = Favoritos.clave(cartas);
    return nodo;
  }

  function listar() {
    const favoritos = Favoritos.lista();
    const claves = favoritos.map((f) => Favoritos.clave(f.cartas));
    vacio.hidden = favoritos.length > 0;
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

  document.addEventListener("favoritos", listar);
  document.addEventListener("DOMContentLoaded", listar);
})();
