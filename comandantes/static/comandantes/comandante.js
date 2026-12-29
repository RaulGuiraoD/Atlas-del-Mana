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
