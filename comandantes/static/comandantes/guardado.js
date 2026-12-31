// Con cuenta: lleva a ella cada cambio y trae lo que haya. Los demás scripts siguen leyendo del navegador.
window.Guardado = (() => {
  const COPIA = "atlas-cuenta";        // de qué cuenta es la copia de este navegador
  const PENDIENTE = "atlas-pendiente"; // cambios sin enviar, por cuenta
  const APARTE = "atlas-aparte";       // lo de este navegador que no entró en la cuenta: vuelve al salir
  const FAVORITOS = "atlas-favoritos";
  const ARTES = "atlas-artes";
  const GRIMORIO = "atlas-grimorio";
  const QUIETO = "atlas-fondo-quieto";
  const RUTA = "/cuenta/guardado";
  const CADA = 5 * 60 * 1000;
  const POR_ENVIO = 500;
  const dePagina = document.querySelector(".a-cuenta").dataset.cuenta;

  function leer(clave) {
    try { return JSON.parse(localStorage.getItem(clave)); } catch { return null; }
  }
  function escribir(clave, valor) {
    try {
      if (valor === null) localStorage.removeItem(clave);
      else localStorage.setItem(clave, typeof valor === "string" ? valor : JSON.stringify(valor));
    } catch { /* sin sitio: se vuelve a leer en la próxima página */ }
  }
  const texto = (clave) => { try { return localStorage.getItem(clave); } catch { return null; } };
  const conAspecto = () => Permisos.deja("aspecto");
  const dueno = () => leer(COPIA)?.cuenta ?? "";

  // Lo pendiente

  const pendientes = (cuenta) => { const uno = leer(PENDIENTE)?.[cuenta]; return Array.isArray(uno) ? uno : []; };
  function ponerPendientes(cuenta, cambios) {
    const todos = leer(PENDIENTE) ?? {};
    if (cambios.length) todos[cuenta] = cambios;
    else delete todos[cuenta];
    escribir(PENDIENTE, Object.keys(todos).length ? todos : null);
  }

  // Lo que hay en el navegador

  const cartasDe = (favorito) => favorito.cartas.map((c) => c.id);
  const deAqui = () => ({
    favoritos: Favoritos.lista(),
    artes: conAspecto() ? leer(ARTES)?.cartas ?? {} : {},
    grimorio: conAspecto() ? texto(GRIMORIO) : null,
    quieto: conAspecto() ? texto(QUIETO) : null,
  });
  function ponerAqui({ favoritos = [], artes = {}, grimorio = null, quieto = null }) {
    escribir(FAVORITOS, favoritos.length ? { version: 1, lista: favoritos } : null);
    if (conAspecto()) {
      escribir(ARTES, Object.keys(artes).length ? { version: 1, cartas: artes } : null);
      escribir(GRIMORIO, grimorio);
      escribir(QUIETO, quieto);
    }
    document.dispatchEvent(new Event("guardado"));
  }
  const ponerCuenta = ({ cuenta, favoritos, artes, aspecto }) => {
    escribir(COPIA, { cuenta, leido: Date.now() });
    ponerAqui({ favoritos, artes, grimorio: aspecto?.grimorio ?? null, quieto: aspecto ? (aspecto.quieto ? "1" : "0") : null });
  };

  // La copia era de una cuenta que ya no está abierta: fuera, y vuelve lo que era de este navegador.
  function salir() {
    if (!dueno()) return;
    const aparte = leer(APARTE);
    escribir(COPIA, { salio: true });
    escribir(APARTE, null);
    ponerAqui(aparte ?? {});
  }

  // Hablar con la cuenta

  const permiso = () => document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)?.[1];
  async function pedir(datos) {
    if (datos && !permiso()) await fetch(RUTA, { cache: "no-store" }); // al leer se recibe el permiso
    const respuesta = await fetch(RUTA, datos
      ? { method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": permiso() ?? "" }, body: JSON.stringify(datos) }
      : { cache: "no-store" });
    return { estado: respuesta.status, datos: respuesta.ok ? await respuesta.json() : null };
  }

  // Verdadero si no queda nada por enviar.
  async function enviar(cuenta) {
    const habia = pendientes(cuenta).length > 0;
    for (let cola = pendientes(cuenta); cola.length; cola = pendientes(cuenta)) {
      const tanda = cola.slice(0, POR_ENVIO);
      const { estado, datos } = await pedir({ cuenta, cambios: tanda });
      if (estado === 401) salir();
      // Un cambio mal hecho no se arregla repitiéndolo.
      if (estado !== 200 && estado !== 400) {
        if (estado === 429) setTimeout(sincronizar, 61000);
        return false;
      }
      ponerPendientes(cuenta, pendientes(cuenta).slice(tanda.length));
      if (estado === 400 || datos.leer) leerYa = true;
    }
    if (habia) document.dispatchEvent(new Event("enviado"));
    return true;
  }

  async function traer() {
    const { estado, datos } = await pedir();
    if (estado === 401) return salir();
    // Si entretanto se ha tocado algo, manda lo tocado.
    if (datos && datos.cuenta === dueno() && !pendientes(datos.cuenta).length) {
      leerYa = false;
      ponerCuenta(datos);
    }
  }

  async function sumar(cuenta) {
    const antes = deAqui();
    const suma = {
      favoritos: antes.favoritos.map((f) => ({ cartas: cartasDe(f), fecha: f.fecha })),
      artes: Object.fromEntries(Object.entries(antes.artes).map(([carta, a]) => [carta, a.id])),
      aspecto: antes.grimorio || antes.quieto === "1" ? { grimorio: antes.grimorio || "atlas", quieto: antes.quieto === "1" } : null,
    };
    const { datos } = await pedir({ cuenta, suma });
    if (!datos) return; // se intenta en la próxima página
    // Lo que se haya marcado mientras tanto también cuenta.
    const conocidos = new Set(antes.favoritos.map((f) => Favoritos.clave(f.cartas)));
    const tarde = Favoritos.lista().filter((f) => !conocidos.has(Favoritos.clave(f.cartas)));
    const dentro = new Set(datos.favoritos.map((f) => Favoritos.clave(f.cartas)));
    const sinSitio = antes.favoritos.filter((f) => !dentro.has(Favoritos.clave(f.cartas)));
    escribir(APARTE, sinSitio.length ? { favoritos: sinSitio } : null);
    ponerCuenta(datos);
    if (tarde.length) {
      escribir(FAVORITOS, { version: 1, lista: [...tarde, ...datos.favoritos] });
      for (const f of tarde) apuntar({ tipo: "anade", cartas: cartasDe(f), fecha: f.fecha });
      document.dispatchEvent(new Event("guardado"));
    }
    bienvenida(cuenta, antes, datos);
  }

  async function bienvenida(cuenta, antes, { nuevos, fuera }) {
    const partes = [
      ...(nuevos.favoritos.length === 1 ? [Idioma.t("1 favorito")] : []),
      ...(nuevos.favoritos.length > 1 ? [Idioma.t("{n} favoritos", { n: nuevos.favoritos.length })] : []),
      ...(nuevos.artes.length === 1 ? [Idioma.t("1 arte elegido")] : []),
      ...(nuevos.artes.length > 1 ? [Idioma.t("{n} artes elegidos", { n: nuevos.artes.length })] : []),
      ...(nuevos.aspecto ? [Idioma.t("tu grimorio")] : []),
    ];
    const llena = fuera ? Idioma.t("Tu cuenta está llena: {n} se quedan en este dispositivo y volverán al cerrar la sesión.", { n: fuera }) : "";
    if (!partes.length) return llena && Favoritos.avisar(llena);
    const ultima = partes.pop();
    const lista = partes.length ? `${partes.join(", ")} ${Idioma.t("y")} ${ultima}` : ultima;
    const ajenos = await Avisos.confirmar({
      titulo: Idioma.t("Tu grimorio ya viaja contigo"),
      texto: [Idioma.t("Hemos pasado a tu cuenta lo que tenías en este dispositivo: {lista}.", { lista }), llena].filter(Boolean).join(" "),
      si: Idioma.t("No son míos"), no: Idioma.t("Perfecto"), manda: "no",
    });
    if (!ajenos) return;
    // Se quitan de la cuenta y vuelven a este navegador al cerrar la sesión.
    escribir(APARTE, antes);
    for (const cartas of nuevos.favoritos) apuntar({ tipo: "quita", cartas });
    for (const carta of nuevos.artes) apuntar({ tipo: "arte", carta, arte: null });
    if (nuevos.aspecto) apuntar({ tipo: "aspecto", grimorio: "", quieto: false });
    leerYa = true;
    sincronizar();
  }

  let leerYa = false;
  async function alDia() {
    // Una página de antes de entrar puede salir de la memoria del navegador: se pregunta antes de borrar nada.
    let cuenta = dePagina;
    if (!cuenta) {
      if (!dueno()) return;
      const { estado, datos } = await pedir();
      if (estado === 401) return salir();
      if (!datos) return;
      cuenta = datos.cuenta;
    }
    if (dueno() && dueno() !== cuenta) salir();
    if (!(await enviar(cuenta))) return;
    if (!dueno()) return sumar(cuenta);
    if (leerYa || !(Date.now() - (leer(COPIA)?.leido ?? 0) < CADA)) await traer();
  }

  // De una en una, también entre pestañas.
  let turno = Promise.resolve();
  function sincronizar() {
    const hacer = () => alDia().catch(() => { /* sin conexión: queda pendiente */ });
    turno = turno.then(() => (navigator.locks ? navigator.locks.request("guardado", hacer) : hacer()));
    return turno;
  }

  // La copia es de una cuenta: cada cambio se apunta antes de enviarlo, por si se corta.
  let reloj;
  function apuntar(cambio) {
    const cuenta = dueno();
    if (!cuenta) return;
    ponerPendientes(cuenta, [...pendientes(cuenta), cambio]);
    clearTimeout(reloj);
    reloj = setTimeout(sincronizar, 300);
  }

  // La cuenta ya no existe: aquí queda lo de este navegador y, si se ha pedido, una copia de sus favoritos.
  function olvidar(conCopia) {
    const aparte = leer(APARTE) ?? {};
    const suyos = conCopia ? Favoritos.lista() : [];
    const ya = new Set(suyos.map((f) => Favoritos.clave(f.cartas)));
    const deAntes = (aparte.favoritos ?? []).filter((f) => !ya.has(Favoritos.clave(f.cartas)));
    ponerPendientes(dueno(), []);
    escribir(COPIA, null);
    escribir(APARTE, null);
    ponerAqui({ ...aparte, favoritos: [...suyos, ...deAntes].slice(0, 200) });
  }

  // Antes de salir, borrar la cuenta o quitar los artes se envía lo pendiente.
  document.addEventListener("submit", async (e) => {
    const formulario = e.target;
    if (!formulario.matches("[data-salir], [data-artes], [data-borrar]")) return;
    e.preventDefault();
    if (formulario.matches("[data-artes]")) {
      const seguro = await Avisos.confirmar({
        titulo: Idioma.t("¿Volver a los artes de siempre?"), texto: Idioma.t("Se quitan los que has elegido, en todos tus dispositivos."), si: Idioma.t("Quitar"),
      });
      if (!seguro) return;
    }
    if (formulario.matches("[data-borrar]")) leerYa = true; // la copia, al día
    await Promise.race([sincronizar(), new Promise((seguir) => setTimeout(seguir, 2000))]);
    if (formulario.matches("[data-salir]")) salir();
    if (formulario.matches("[data-artes]") && dueno()) escribir(COPIA, { cuenta: dueno(), leido: 0 });
    formulario.submit();
  });
  document.addEventListener("permisos", () => { leerYa = true; sincronizar(); });
  addEventListener("online", sincronizar);
  addEventListener("pageshow", (e) => e.persisted && sincronizar());
  document.addEventListener("DOMContentLoaded", () => {
    const borrada = document.querySelector("[data-borrada]");
    if (borrada && !dePagina && dueno()) olvidar(borrada.dataset.borrada === "copia");
    sincronizar();
  });

  return { apuntar, haSalido: () => Boolean(leer(COPIA)?.salio) && !dueno() };
})();
