// Sugerencias: sin JavaScript también se envían; esto solo ayuda a rellenarlas.
const formulario = document.querySelector(".sugerir form");
if (formulario) {
  const { texto, comandante, carta } = formulario.elements;
  const cuenta = formulario.querySelector(".cuenta");
  const contar = () => { cuenta.textContent = Idioma.t("{n} de {total}", { n: texto.value.length, total: texto.maxLength }); };
  texto.addEventListener("input", contar);
  contar();

  if (comandante) {
    const bloque = formulario.querySelector(".que-estilo");
    const vacio = formulario.querySelector(".sin-estilos");
    let tiene = carta.value ? formulario.dataset.tiene.split(",").filter(Boolean) : null;

    // Solo los estilos que cambiarían algo: los que le faltan, o los que ya tiene.
    const ajustar = () => {
      const motivo = formulario.elements.motivo.value;
      const deEstilo = ["juego", "sobra"].includes(motivo);
      bloque.hidden = !deEstilo;
      let quedan = 0;
      for (const opcion of bloque.querySelectorAll("input")) {
        const sirve = deEstilo && (!tiene || tiene.includes(opcion.value) === (motivo === "sobra"));
        opcion.closest("label").hidden = !sirve;
        opcion.disabled = !sirve;
        opcion.required = sirve;
        if (!sirve) opcion.checked = false;
        quedan += sirve;
      }
      vacio.hidden = !deEstilo || quedan > 0;
      texto.required = ["dato", "otra"].includes(motivo);
      formulario.querySelector(".escribir small").hidden = texto.required;
    };

    const opciones = desplegable(comandante, "opciones-comandante", elegir);
    comandante.after(opciones.nodo);
    function elegir(c) {
      comandante.value = c.nombre;
      carta.value = c.oracle_id;
      tiene = c.estilos;
      opciones.cerrar();
      ajustar();
    }
    comandante.addEventListener("input", () => {
      carta.value = "";
      tiene = null;
      ajustar();
    });
    comandante.addEventListener("keydown", (e) => {
      if (e.key !== "Enter" || !opciones.marcada()) return;
      e.preventDefault();
      elegir(opciones.marcada());
    });
    for (const m of formulario.elements.motivo) m.addEventListener("change", ajustar);
    ajustar();
  }

  const enviar = formulario.querySelector(".boton");
  formulario.addEventListener("submit", () => { enviar.disabled = true; });
  addEventListener("pageshow", () => { enviar.disabled = false; });
}
