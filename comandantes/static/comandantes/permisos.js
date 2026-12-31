// Qué puede recordar este navegador. Va antes que los scripts que guardan algo.
const Permisos = (() => {
  const CLAVE = "atlas-cookies";
  const GRUPOS = {
    aspecto: ["atlas-grimorio", "atlas-fondo-quieto", "atlas-artes"],
    partida: ["atlas-mesa"],
  };

  function leer() {
    try {
      const datos = JSON.parse(localStorage.getItem(CLAVE));
      return typeof datos?.fecha === "string" ? datos : null;
    } catch {
      return null;
    }
  }

  // Sin respuesta, sí: son preferencias que elige cada uno.
  const deja = (grupo) => leer()?.[grupo] !== false;

  // Falta preguntar, o hace más de seis meses. Mientras, vale lo último que se dijo.
  function pendiente() {
    const datos = leer();
    if (!datos) return true;
    const fecha = new Date(datos.fecha);
    fecha.setMonth(fecha.getMonth() + 6);
    return !(fecha > new Date());
  }

  function poner(elegido) {
    const datos = { version: 1, fecha: new Date().toISOString() };
    try {
      for (const [grupo, claves] of Object.entries(GRUPOS)) {
        datos[grupo] = Boolean(elegido[grupo]);
        if (!datos[grupo]) for (const clave of claves) localStorage.removeItem(clave);
      }
      localStorage.setItem(CLAVE, JSON.stringify(datos));
    } catch { /* sin memoria no hay nada que recordar */ }
    document.dispatchEvent(new CustomEvent("permisos"));
  }

  // Lo que se puede apagar se guarda por aquí.
  function guardar(clave, valor) {
    const grupo = Object.keys(GRUPOS).find((g) => GRUPOS[g].includes(clave));
    if (deja(grupo)) localStorage.setItem(clave, valor);
  }

  return { CLAVE, GRUPOS: Object.keys(GRUPOS), deja, pendiente, poner, guardar };
})();
