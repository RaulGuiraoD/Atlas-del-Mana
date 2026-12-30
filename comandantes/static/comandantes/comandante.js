// Recuerda en el dispositivo lo que has votado: la web lo olvida cada noche.
(() => {
  const votos = document.querySelector("#votos");
  if (!votos) return;
  const { carta, mio } = votos.dataset;
  let guardados = {};
  try { guardados = JSON.parse(localStorage.getItem("atlas-votos")) || {}; } catch { /* sin memoria, se vota igual */ }
  if (mio) {
    guardados[carta] = mio;
    try { localStorage.setItem("atlas-votos", JSON.stringify(guardados)); } catch { /* idem */ }
  } else if (typeof guardados[carta] === "string") {
    const aviso = votos.querySelector(".mi-voto");
    aviso.querySelector("b").textContent = guardados[carta];
    aviso.hidden = false;
    votos.querySelector(".votar").hidden = true;
  }
})();

// Buscar otro comandante: al elegirlo, a su página. Sin elegir, los resultados de siempre.
(() => {
  const formulario = document.querySelector(".otra-carta form");
  const campo = formulario.elements.nombre;
  const ir = (c) => location.assign(`${Idioma.raiz}/comandante?carta=${encodeURIComponent(c.oracle_id)}`);
  const opciones = desplegable(campo, "opciones-otra", ir);
  formulario.append(opciones.nodo);
  formulario.addEventListener("submit", (e) => {
    if (!opciones.marcada()) return;
    e.preventDefault();
    ir(opciones.marcada());
  });
})();
