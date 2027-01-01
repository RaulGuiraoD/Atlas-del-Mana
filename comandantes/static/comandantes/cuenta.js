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
    if (e.target.closest("[data-fondo]")) document.querySelector(".fondo-vivo").click();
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

  // El aspecto se elige aquí mismo: se dice el que se está viendo.
  const aspecto = document.getElementById("aspecto");
  if (aspecto) {
    const raiz = document.documentElement;
    const [libro, fondo] = [aspecto.querySelector("[data-libro-actual]"), aspecto.querySelector("[data-fondo-actual]")];
    const mando = aspecto.querySelector("[data-fondo]");
    const decir = () => {
      const quieto = "quieto" in raiz.dataset;
      libro.textContent = document.querySelector(`.lomo[data-libro="${raiz.dataset.grimorio || "atlas"}"] b`).textContent;
      fondo.textContent = quieto ? Idioma.t("Parado") : Idioma.t("Encendido");
      mando.textContent = quieto ? Idioma.t("Encender") : Idioma.t("Parar");
    };
    decir();
    new MutationObserver(decir).observe(raiz, { attributeFilter: ["data-grimorio", "data-quieto"] });
    for (const boton of aspecto.querySelectorAll("button")) boton.hidden = false;
  }

  // Lo guardado cambia mientras se mira: al entrar se suma lo del navegador.
  const zona = document.getElementById("guardado");
  if (!zona) return;
  async function repasar() {
    try {
      const respuesta = await fetch(location.pathname, { cache: "no-store" });
      const nueva = new DOMParser().parseFromString(await respuesta.text(), "text/html").getElementById("guardado");
      if (nueva && nueva.textContent !== zona.textContent) zona.replaceChildren(...nueva.childNodes);
    } catch { /* sin conexión: se ve al volver a entrar */ }
  }
  document.addEventListener("guardado", repasar);
  document.addEventListener("enviado", repasar);
})();
