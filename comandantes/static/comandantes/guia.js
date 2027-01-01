// Las demostraciones de la guía: una mano va paso a paso y el texto se marca a la vez.
// `data-paso="a-b"`: desde qué paso y hasta cuál vale algo. `data-mano="n"`: dónde pulsa en ese paso.
(() => {
  const quieto = matchMedia("(prefers-reduced-motion: reduce)");
  const VIAJE = 900, LEER = 2300, FINAL = 3200;

  function montar(demo) {
    const lienzo = demo.querySelector(".lienzo");
    const mano = demo.querySelector(".mano");
    const boton = demo.querySelector(".pausa");
    const pasos = [...demo.parentElement.querySelectorAll("ol > li")];
    const piezas = [...lienzo.querySelectorAll("[data-paso]")].map((nodo) => {
      const [desde, hasta] = nodo.dataset.paso.split("-").map(Number);
      // Lo que se va después del primer paso ya está al empezar.
      return { nodo, desde: hasta && desde === 1 ? 0 : desde, hasta: hasta ?? Infinity };
    });
    let paso = 0, reloj = 0, aLaVista = false, parada = quieto.matches;

    function poner(n) {
      paso = n;
      for (const { nodo, desde, hasta } of piezas) nodo.classList.toggle("ya", n >= desde && n <= hasta);
    }
    const marcar = (n) => pasos.forEach((li, i) => li.classList.toggle("va", i === n - 1));

    function senalar(n) {
      const donde = lienzo.querySelector(`[data-mano="${n}"]`);
      mano.classList.toggle("fuera", !donde);
      if (!donde) return;
      const caja = lienzo.getBoundingClientRect(), suya = donde.getBoundingClientRect();
      mano.style.transform = `translate(${suya.left - caja.left + suya.width * 0.6}px, ${suya.top - caja.top + suya.height * 0.55}px)`;
    }

    function seguir() {
      if (paso === pasos.length) {
        poner(0);
        marcar(0);
        mano.classList.add("fuera");
        reloj = setTimeout(seguir, 700);
        return;
      }
      const n = paso + 1;
      marcar(n);
      senalar(n);
      reloj = setTimeout(() => {
        mano.classList.add("pulsa");
        poner(n);
        reloj = setTimeout(() => {
          mano.classList.remove("pulsa");
          reloj = setTimeout(seguir, n === pasos.length ? FINAL : LEER);
        }, 250);
      }, VIAJE);
    }

    // Solo se mueve la que se está viendo.
    function decidir() {
      clearTimeout(reloj);
      mano.classList.remove("pulsa");
      const anda = aLaVista && !parada && !document.hidden;
      if (anda) reloj = setTimeout(seguir, 400);
      demo.classList.toggle("parada", parada);
      const dice = parada ? Idioma.t("Ver la demostración") : Idioma.t("Parar la demostración");
      boton.setAttribute("aria-label", dice);
      boton.dataset.pista = dice;
    }

    boton.addEventListener("click", () => { parada = !parada; decidir(); });
    document.addEventListener("visibilitychange", decidir);
    new IntersectionObserver(([e]) => {
      if (e.isIntersecting === aLaVista) return;
      aLaVista = e.isIntersecting;
      decidir();
    }, { threshold: 0.5 }).observe(demo);

    demo.hidden = false;
    mano.classList.add("fuera");
    poner(parada ? pasos.length : 0);
    decidir();
  }

  document.querySelectorAll(".demo").forEach(montar);
})();
