"use strict";
// El glosario como libro: un marcapáginas por capítulo y páginas que pasan.
const tomo = document.querySelector(".tomo");
const capitulos = [...tomo.querySelectorAll(".capitulo")];

function crear(tipo, clase, texto) {
  const elemento = document.createElement(tipo);
  elemento.className = clase;
  if (texto) elemento.textContent = texto;
  return elemento;
}

if (capitulos.length) {
  const estrecho = window.matchMedia("(max-width: 899px)");
  const porPagina = () => (estrecho.matches ? 4 : 6);
  let actual = capitulos.find((c) => c.open) || capitulos[0];
  let pagina = 0;

  const indice = crear("nav", "marcapaginas");
  indice.setAttribute("aria-label", "Capítulos");
  const anterior = crear("button", "boton suave", "❮ Anterior");
  const siguiente = crear("button", "boton suave", "Siguiente ❯");
  const cuenta = crear("span", "cuenta");
  const pie = crear("div", "pasar");
  anterior.type = siguiente.type = "button";
  pie.append(anterior, cuenta, siguiente);

  function mostrar(sentido) {
    const n = porPagina();
    const entradas = [...actual.querySelectorAll(".entrada")];
    const total = Math.max(1, Math.ceil(entradas.length / n));
    pagina = Math.min(Math.max(pagina, 0), total - 1);
    capitulos.forEach((c) => {
      c.open = true;
      c.hidden = c !== actual;
    });
    entradas.forEach((e, i) => (e.hidden = Math.floor(i / n) !== pagina));
    [...indice.children].forEach((b, i) => b.setAttribute("aria-current", capitulos[i] === actual));
    cuenta.textContent = `Página ${pagina + 1} de ${total}`;
    anterior.disabled = pagina === 0;
    siguiente.disabled = pagina === total - 1;
    const hojas = actual.querySelector(".hojas");
    hojas.classList.remove("pasa", "vuelve");
    void hojas.offsetWidth;
    if (sentido) hojas.classList.add(sentido);
  }

  capitulos.forEach((capitulo) => {
    const boton = crear("button", "marca", capitulo.dataset.titulo);
    boton.type = "button";
    boton.addEventListener("click", () => {
      actual = capitulo;
      pagina = 0;
      mostrar("pasa");
    });
    indice.append(boton);
  });
  anterior.addEventListener("click", () => { pagina -= 1; mostrar("vuelve"); });
  siguiente.addEventListener("click", () => { pagina += 1; mostrar("pasa"); });
  document.addEventListener("keydown", (e) => {
    if (e.target.closest("input")) return;
    if (e.key === "ArrowRight") siguiente.click();
    if (e.key === "ArrowLeft") anterior.click();
  });
  estrecho.addEventListener("change", () => mostrar());

  tomo.classList.add("libreta");
  tomo.prepend(indice);
  tomo.append(pie);
  mostrar();
}
