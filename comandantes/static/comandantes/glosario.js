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
      descripcion: limpio([...entrada.querySelectorAll(".texto p")].map((p) => p.textContent).join(" ")),
    })));

  // Relacionados: habilidades y mecánicas que la descripción nombra.
  // Estilos y razas quedan fuera: sus nombres son palabras corrientes.
  const nombrados = terminos.filter((t) => ["habilidad", "mecanica"].includes(t.capitulo.dataset.clave));
  const aparece = (texto, nombre) => nombre.length > 3 &&
    new RegExp(`(^|[^a-z0-9])${limpio(nombre).replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}($|[^a-z0-9])`).test(texto);
  for (const termino of terminos) {
    // «El defensor» es un jugador, no la habilidad Defensor.
    const hallados = new Map(nombrados.filter((o) => o.nombre !== termino.nombre && !["Defensor", "Defender"].includes(o.nombre) &&
      (aparece(termino.descripcion, o.nombre) || aparece(termino.descripcion, o.ingles))).map((o) => [o.nombre, o]));
    const otros = [...hallados.values()].slice(0, 6);
    if (!otros.length) continue;
    const lista = crear("p", "relacionados", Idioma.t("En esta descripción: "));
    for (const otro of otros) {
      const boton = crear("button", "enlace", otro.nombre);
      boton.addEventListener("click", () => ver(otro));
      lista.append(boton);
    }
    termino.entrada.querySelector(".texto").append(lista);
  }

  // Cartas de ejemplo: las flechas dan la vuelta a la carta y sale otra.
  const quieto = window.matchMedia("(prefers-reduced-motion: reduce)");
  const girar = (carta, desde, hasta, easing) => quieto.matches ? null :
    carta.animate({ transform: [desde, hasta].map((g) => `perspective(60rem) rotateY(${g}deg)`) },
      { duration: 190, easing }).finished;

  function pasarCartas(entrada) {
    const cartas = [...entrada.querySelectorAll("a.ejemplo")];
    if (cartas.length < 2) return;
    let actual = 0;
    let ocupada = false;
    const cuenta = crear("span", "cuenta", Idioma.t("{n} de {total}", { n: 1, total: cartas.length }));
    cuenta.setAttribute("role", "status");
    const cargar = (carta) => { carta.querySelector("img").loading = "eager"; };

    async function mover(paso) {
      if (ocupada) return;
      ocupada = true;
      const sale = cartas[actual];
      actual = (actual + paso + cartas.length) % cartas.length;
      const entra = cartas[actual];
      cargar(entra);
      cargar(cartas[(actual + paso + cartas.length) % cartas.length]);
      await girar(sale, 0, paso * -90, "ease-in");
      entra.hidden = false;
      sale.hidden = true;
      cuenta.textContent = Idioma.t("{n} de {total}", { n: actual + 1, total: cartas.length });
      await girar(entra, paso * 90, 0, "ease-out");
      ocupada = false;
    }

    const mandos = crear("div", "mandos");
    for (const [paso, signo, nombre] of [[-1, "❮", Idioma.t("Ejemplo anterior")], [1, "❯", Idioma.t("Ejemplo siguiente")]]) {
      const boton = crear("button", "flecha", signo);
      boton.setAttribute("aria-label", nombre);
      boton.addEventListener("click", () => mover(paso));
      mandos.append(boton);
    }
    mandos.children[0].after(cuenta);
    entrada.querySelector(".ejemplos").append(mandos);
  }
  terminos.forEach((t) => pasarCartas(t.entrada));

  const marcas = crear("nav", "marcapaginas");
  marcas.setAttribute("aria-label", Idioma.t("Capítulos"));
  for (const capitulo of capitulos) {
    const boton = crear("button", "marca");
    // En el móvil caben los cinco en una fila con el nombre corto.
    boton.append(crear("i"), crear("span", "largo-marca", capitulo.dataset.titulo), crear("span", "corto", capitulo.dataset.corto));
    boton.dataset.clave = capitulo.dataset.clave;
    boton.addEventListener("click", () => ver(terminos.find((t) => t.capitulo === capitulo)));
    marcas.append(boton);

    const indice = crear("div", "indice");
    const filtrar = crear("input", "filtrar");
    filtrar.type = "search";
    filtrar.maxLength = 40;
    filtrar.placeholder = Idioma.t("Buscar en el índice…");
    filtrar.setAttribute("aria-label", Idioma.t("Buscar en {que}", { que: capitulo.dataset.titulo }));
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

  // Se apunta el término abierto para que siga ahí al volver de una carta.
  const seña = (t) => `${t.capitulo.dataset.clave}/${t.nombre}`;

  function ver(termino, desdeIndice) {
    history.replaceState({ ...history.state, termino: seña(termino) }, "");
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
  const anterior = history.state?.termino;
  ver(terminos.find((t) => seña(t) === anterior) || terminos.find((t) => t.capitulo.open) || terminos[0]);
}
