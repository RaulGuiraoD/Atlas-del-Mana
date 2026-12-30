// El ritmo de todo lo que se mueve sin parar: fondo, figuras y pentágono.
// A su aire, cada animación iría a la frecuencia de la pantalla (hasta 165 veces por segundo) y obligaría a rehacer la página entera.
window.Latido = (() => {
  const RITMO = 30;
  const MARGEN = 4; // los cuadros de la pantalla no caen justo en cada latido
  const ZONAS = ".magia, .pentagono";
  const raiz = document.documentElement;
  const tareas = new Set();
  const animaciones = new Set();
  let espera = 0;
  let cuadro = 0;
  let anterior = 0;

  const parada = (animacion) => "quieto" in raiz.dataset && animacion.effect.target.closest(".magia");

  // Las animaciones siguen escritas en CSS; aquí se paran y se adelantan a mano.
  function adoptar(elemento) {
    for (const animacion of elemento.getAnimations({ subtree: true })) {
      if (animaciones.has(animacion) || animacion.effect.getTiming().iterations !== Infinity) continue;
      animacion.pause();
      animaciones.add(animacion);
    }
    despertar();
  }

  function latir(ahora) {
    cuadro = 0;
    const paso = ahora - anterior;
    if (paso < 1000 / RITMO - MARGEN) return pedir();
    anterior = ahora;
    // Primero se lee todo y luego se escribe: alternarlo obliga a recalcular los estilos en cada una.
    const horas = [];
    for (const animacion of animaciones) {
      // Una animación quitada por el CSS revive si se le pone hora.
      if (animacion.playState === "idle") animaciones.delete(animacion);
      else if (!parada(animacion)) horas.push([animacion, animacion.currentTime + Math.min(paso, 100)]);
    }
    for (const [animacion, hora] of horas) animacion.currentTime = hora;
    for (const tarea of tareas) tarea(ahora);
    // Entre latido y latido no se pide nada al navegador.
    if (horas.length || tareas.size) espera = setTimeout(() => { espera = 0; pedir(); }, 1000 / RITMO - 2 * MARGEN);
  }
  function pedir() { cuadro = requestAnimationFrame(latir); }
  function despertar() { if (!espera && !cuadro) pedir(); }

  for (const zona of document.querySelectorAll(ZONAS)) {
    adoptar(zona);
    zona.addEventListener("animationstart", (e) => adoptar(e.target));
  }
  new MutationObserver(despertar).observe(raiz, { attributeFilter: ["data-quieto"] });

  return {
    encender(tarea) { tareas.add(tarea); despertar(); },
    apagar(tarea) { tareas.delete(tarea); },
  };
})();
