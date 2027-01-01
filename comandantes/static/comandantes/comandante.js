// Recuerda en el dispositivo lo que has votado: la web lo olvida cada noche.
(() => {
  const votos = document.querySelector("#votos");
  if (!votos) return;
  const { carta, mio, quien } = votos.dataset;
  const cual = quien ? `${quien}:${carta}` : carta; // cada cuenta, los suyos
  const formulario = votos.querySelector(".votar");
  let guardados = {};
  try { guardados = JSON.parse(localStorage.getItem("atlas-votos")) || {}; } catch { /* sin memoria, se vota igual */ }
  if (mio) {
    guardados[cual] = mio;
    try { localStorage.setItem("atlas-votos", JSON.stringify(guardados)); } catch { /* idem */ }
  } else if (typeof guardados[cual] === "string") {
    const aviso = votos.querySelector(".mi-voto");
    aviso.querySelector("b").textContent = guardados[cual];
    aviso.hidden = false;
    formulario.hidden = true;
  }

  // Al llegar al tope, los demás esperan a que se quite alguno.
  const casillas = [...formulario.querySelectorAll("[name=estilo]")];
  const marcadas = () => casillas.filter((c) => c.checked);
  const topar = () => {
    const lleno = marcadas().length >= Number(votos.dataset.tope);
    for (const casilla of casillas) casilla.disabled = lleno && !casilla.checked;
  };
  formulario.addEventListener("change", topar);
  topar();

  // Un toque sin querer no vota: antes se pregunta.
  let seguro = false;
  formulario.addEventListener("submit", async (e) => {
    const boton = e.submitter;
    if (boton?.name === "quitar") {
      delete guardados[cual];
      try { localStorage.setItem("atlas-votos", JSON.stringify(guardados)); } catch { /* idem */ }
      return;
    }
    if (seguro) return;
    const escrito = formulario.elements.texto.value.trim();
    const como = [...marcadas().map((c) => c.nextElementSibling.textContent), escrito].filter(Boolean).join(", ");
    if (!como) return; // el servidor pide que se elija algo
    e.preventDefault();
    seguro = await Avisos.confirmar({
      titulo: Idioma.t("¿Votar «{estilo}»?", { estilo: como }),
      texto: Idioma.t("Contará como tu forma de jugar {carta}. Hoy aún podrás cambiarlo o quitarlo.", { carta: votos.dataset.nombre }),
      si: Idioma.t("Votar"),
    });
    if (seguro) formulario.requestSubmit(boton);
  });
  // Al volver atrás, se pregunta otra vez.
  addEventListener("pageshow", () => { seguro = false; topar(); });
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
