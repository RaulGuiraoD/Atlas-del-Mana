// «Ver» la contraseña que se está escribiendo. Sin JavaScript el botón no sale.
document.querySelectorAll(".ver").forEach((boton) => {
  const campo = document.getElementById(boton.getAttribute("aria-controls"));
  const letrero = boton.querySelector("b");
  const ver = letrero.textContent;
  const poner = (visible) => {
    campo.type = visible ? "text" : "password";
    letrero.textContent = visible ? boton.dataset.ocultar : ver;
  };
  boton.hidden = false;
  boton.addEventListener("click", () => poner(campo.type === "password"));
  // Al enviar vuelve a ocultarse: así el navegador no la recuerda como un texto cualquiera.
  campo.form.addEventListener("submit", () => poner(false));
});

// «Mantener la sesión abierta» vale también para Google, que va en otro formulario.
document.querySelector("[data-google]")?.addEventListener("submit", (e) => {
  e.target.querySelector("[name=remember]")?.remove();
  if (!document.querySelector(".tomo form:not([data-google]) [name=remember]")?.checked) return;
  e.target.append(Object.assign(document.createElement("input"), { type: "hidden", name: "remember", value: "on" }));
});

// Mi cuenta. Sin JavaScript, el grimorio se cambia arriba y borrar tiene su página.
(() => {
  for (const copia of document.querySelectorAll("[data-copia]")) copia.hidden = false;

  const ventana = document.querySelector("dialog.borrar");
  document.addEventListener("click", (e) => {
    if (e.target.closest("[data-grimorio-abrir]")) document.querySelector("[data-abre-estanteria]").click();
    if (!ventana?.showModal) return;
    if (e.target.closest("[data-abre-borrar]")) {
      e.preventDefault();
      ventana.showModal();
    } else if (e.target === ventana || e.target.closest("[data-cancelar]")) {
      e.preventDefault();
      ventana.close();
    }
  });
  ventana?.addEventListener("close", () => ventana.querySelector("form").reset());

  // Lo que cambia mientras se mira: al entrar se suma lo del navegador, y el grimorio se elige aquí mismo.
  const guardado = document.getElementById("guardado");
  if (!guardado) return;
  const alDia = () => { for (const boton of guardado.querySelectorAll("[data-grimorio-abrir]")) boton.hidden = false; };
  async function repasar() {
    try {
      const respuesta = await fetch(location.pathname, { cache: "no-store" });
      const nuevo = new DOMParser().parseFromString(await respuesta.text(), "text/html").getElementById("guardado");
      if (!nuevo || nuevo.innerHTML === guardado.innerHTML) return;
      const tenia = guardado.contains(document.activeElement);
      guardado.replaceChildren(...nuevo.childNodes);
      alDia();
      if (tenia) guardado.querySelector("[data-grimorio-abrir]").focus();
    } catch { /* sin conexión: se ve al volver a entrar */ }
  }
  alDia();
  document.addEventListener("guardado", repasar);
  document.addEventListener("enviado", repasar);
})();
