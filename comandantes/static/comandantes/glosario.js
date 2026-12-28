"use strict";
// La enciclopedia: marcapáginas, índice de términos a la izquierda y el término a la derecha.
const tomo = document.querySelector(".tomo");
const capitulos = [...tomo.querySelectorAll(".capitulo")];
const limpio = (t) => t.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

function crear(tipo, clase, texto) {
  const elemento = document.createElement(tipo);
  if (clase) elemento.className = clase;
  if (texto) elemento.textContent = texto;
  if (tipo === "button") elemento.type = "button";
  return elemento;
}

if (capitulos.length) {
  const terminos = capitulos.flatMap((capitulo) =>
    [...capitulo.querySelectorAll(".entrada")].map((entrada) => ({
      capitulo,
      entrada,
      nombre: entrada.querySelector("h2").firstChild.textContent.trim(),
      ingles: (entrada.querySelector("h2 span")?.textContent || "").replace(/[()]/g, ""),
      descripcion: limpio(entrada.querySelector("p").textContent),
    })));

  // Relacionados: habilidades y mecánicas que la descripción nombra.
  // Estilos y razas quedan fuera: sus nombres son palabras corrientes.
  const nombrados = terminos.filter((t) => ["habilidad", "mecanica"].includes(t.capitulo.dataset.clave));
  const aparece = (texto, nombre) => nombre.length > 3 &&
    new RegExp(`(^|[^a-z0-9])${limpio(nombre).replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}($|[^a-z0-9])`).test(texto);
  for (const termino of terminos) {
    // «El defensor» es un jugador, no la habilidad Defensor.
    const hallados = new Map(nombrados.filter((o) => o.nombre !== termino.nombre && o.nombre !== "Defensor" &&
      (aparece(termino.descripcion, o.nombre) || aparece(termino.descripcion, o.ingles))).map((o) => [o.nombre, o]));
    const otros = [...hallados.values()].slice(0, 6);
    if (!otros.length) continue;
    const lista = crear("p", "relacionados", "En esta descripción: ");
    for (const otro of otros) {
      const boton = crear("button", "enlace", otro.nombre);
      boton.addEventListener("click", () => ver(otro));
      lista.append(boton);
    }
    termino.entrada.querySelector("div").append(lista);
  }

  const marcas = crear("nav", "marcapaginas");
  marcas.setAttribute("aria-label", "Capítulos");
  for (const capitulo of capitulos) {
    const boton = crear("button", "marca", capitulo.dataset.titulo);
    boton.dataset.clave = capitulo.dataset.clave;
    boton.addEventListener("click", () => ver(terminos.find((t) => t.capitulo === capitulo)));
    marcas.append(boton);

    const indice = crear("div", "indice");
    const filtrar = crear("input", "filtrar");
    filtrar.type = "search";
    filtrar.maxLength = 40;
    filtrar.placeholder = "Buscar en el índice…";
    filtrar.setAttribute("aria-label", `Buscar en ${capitulo.dataset.titulo}`);
    const lista = crear("ul");
    for (const termino of terminos.filter((t) => t.capitulo === capitulo)) {
      const fila = crear("li");
      termino.boton = crear("button", "", termino.nombre);
      termino.boton.addEventListener("click", () => ver(termino, true));
      fila.append(termino.boton);
      lista.append(fila);
    }
    filtrar.addEventListener("input", () => {
      for (const fila of lista.children) {
        fila.hidden = !limpio(fila.textContent).includes(limpio(filtrar.value));
      }
    });
    indice.append(filtrar, lista);
    capitulo.querySelector(".hojas").before(indice);
  }

  function ver(termino, desdeIndice) {
    for (const capitulo of capitulos) {
      capitulo.open = true;
      capitulo.hidden = capitulo !== termino.capitulo;
    }
    for (const otro of terminos) {
      otro.entrada.hidden = otro !== termino;
      otro.boton.setAttribute("aria-current", otro === termino);
    }
    [...marcas.children].forEach((b, i) => b.setAttribute("aria-current", capitulos[i] === termino.capitulo));
    const lista = termino.boton.closest("ul");
    const fila = termino.boton.parentElement;
    if (!desdeIndice) lista.scrollTop = fila.offsetTop - lista.offsetTop;
    const hojas = termino.capitulo.querySelector(".hojas");
    hojas.classList.remove("pasa");
    void hojas.offsetWidth;
    hojas.classList.add("pasa");
    if (desdeIndice && window.matchMedia("(max-width: 899px)").matches) {
      hojas.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }

  tomo.classList.add("libreta");
  tomo.prepend(marcas);
  ver(terminos.find((t) => t.capitulo.open) || terminos[0]);
}
