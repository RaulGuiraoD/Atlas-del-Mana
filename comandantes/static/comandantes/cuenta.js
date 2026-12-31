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
