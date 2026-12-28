// Fondo de cada grimorio, dibujado con WebGL detrás del contenido. Sin WebGL quedan los colores y listo.
(() => {
  const COMUN = `#version 300 es
precision highp float;
uniform vec2 tam; uniform float t; out vec4 salida;
float azar(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float azar3(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float ruido(vec3 p) {
  vec3 i = floor(p), f = fract(p); f = f * f * f * (f * (f * 6. - 15.) + 10.);
  vec2 e = vec2(0, 1);
  return mix(mix(mix(azar3(i), azar3(i + e.yxx), f.x), mix(azar3(i + e.xyx), azar3(i + e.yyx), f.x), f.y),
             mix(mix(azar3(i + e.xxy), azar3(i + e.yxy), f.x), mix(azar3(i + e.xyy), azar3(i + 1.), f.x), f.y), f.z);
}
float nube(vec3 p) { float s = 0., a = .5; for (int i = 0; i < 4; i++) { s += a * ruido(p); p.xy = mat2(1.6, 1.2, -1.2, 1.6) * p.xy; a *= .5; } return s / .9375; }
// Color sobre lo que ya hay, con alfa premultiplicado.
void echar(inout vec4 c, vec3 color, float a) { a = clamp(a, 0., 1.); c = vec4(color * a, a) + c * (1. - a); }
void luz(inout vec4 c, vec3 color, float a) { c.rgb += color * max(a, 0.); }
void main() {
  vec2 p = gl_FragCoord.xy / tam;           // 0 a 1, y hacia arriba
  float ancho = tam.x / tam.y;
  vec2 q = vec2(p.x * ancho, p.y);          // en altos de pantalla
  float corto = min(1., ancho);
  float lado = smoothstep(.45, 1., abs(p.x - .5) * 2.);   // el centro es del contenido
  float borde = min(min(q.x, ancho - q.x), min(p.y, 1. - p.y)) / corto;
  vec4 c = vec4(0);
`;
  const ESCENAS = {
    // Un mapa que se redibuja: curvas de nivel, costa con sus aguas y papel envejecido.
    atlas: { escala: 1, cuadros: 20, codigo: `
  float h = nube(vec3(q * 1.5 + 7., t * .006));
  float v = h * 22., g = fwidth(v);
  float curva = 1. - smoothstep(.4, 1.5, abs(fract(v + .5) - .5) / g);
  float maestra = 1. - smoothstep(.5, 1.5, abs(fract(v / 5. + .5) - .5) * 5. / g);
  float mar = .43, dc = (h - mar) * 22. / g;
  float costa = 1. - smoothstep(.6, 1.7, abs(dc));
  float aguas = step(h, mar) * smoothstep(mar - .05, mar, h) * (1. - smoothstep(.3, 1.2, abs(fract(gl_FragCoord.y / 5.) - .5) * 5.));
  float tierra = step(mar, h);
  float fuerza = mix(.22, 1., lado);
  vec3 tinta = vec3(.36, .23, .14);
  float mancha = nube(vec3(q * 3., 4.));
  echar(c, vec3(.42, .24, .1), .5 * exp(-borde * 13.) * (.5 + mancha) + .1 * smoothstep(.55, .75, mancha));
  echar(c, vec3(.45, .33, .18), .1 * step(h, mar) * fuerza);
  echar(c, tinta, (tierra * (curva * .17 + maestra * .17) + aguas * .22) * fuerza);
  echar(c, tinta, costa * .42 * fuerza);` },
    // La página arde muy despacio por los bordes.
    maldito: { escala: .6, cuadros: 30, codigo: `
  float n = nube(vec3(q * 4.5, t * .012)), fino = nube(vec3(q * 17., 3.));
  // Arriba y abajo hay botones y texto: ahí el fuego se queda en el filo.
  float filo = min(min(q.x, ancho - q.x), min(p.y * 9., (1. - p.y) * 2.8)) / corto;
  float f = filo - .002 - .05 * n * n * 1.7 - .012 * fino;
  float brasa = nube(vec3(q * 7. + 9., t * .22));
  float humo = nube(vec3(q * 2.2 + vec2(nube(vec3(q * 2., t * .03)) * 1.2, -t * .035), t * .025));
  echar(c, vec3(.3, .16, .13), .3 * smoothstep(.45, .85, humo) * mix(.35, 1., lado));
  echar(c, vec3(.1, .035, .02), .5 * exp(-max(f, 0.) * 26.));
  echar(c, vec3(.012, .008, .008), .8 * (1. - smoothstep(-.012, .006, f)));
  float viva = smoothstep(.42, .72, brasa);
  luz(c, vec3(1., .3, .06), viva * (.42 * exp(-abs(f) * 300.) + .13 * exp(-abs(f) * 50.)));
  luz(c, vec3(1., .72, .35), viva * viva * .3 * exp(-abs(f) * 800.));
  luz(c, vec3(.9, .2, .05), .15 * viva * smoothstep(.62, .7, fino) * (1. - smoothstep(-.03, 0., f)) * exp(f * 40.));` },
    // Luz que baja del agua y algo muy grande al fondo.
    abisal: { escala: .6, cuadros: 30, codigo: `
  float red = pow(clamp(ruido(vec3(q * 9. + ruido(vec3(q * 4., t * .15)) * 2.5, t * .18)), 0., 1.), 2.);
  float hondo = smoothstep(.2, 1.05, p.y);
  float haz = ruido(vec3((q.x + q.y * .35) * 5., 1., t * .05)) * ruido(vec3((q.x + q.y * .35) * 11., 5., t * .08));
  luz(c, vec3(.16, .55, .55), hondo * hondo * (haz * .55 + red * .1) * mix(.55, 1., lado));
  echar(c, vec3(.004, .02, .032), .75 * (1. - smoothstep(0., .55, p.y)) * mix(.45, 1., lado));
  for (int i = 0; i < 5; i++) {
    float k = float(i), der = mod(k, 2.), dir = 1. - 2. * der, cerca = 1. - .2 * k;
    float alto = (.92 - .13 * k) * mix(.7, 1., corto), y = p.y / alto;
    if (y > 1.) continue;
    float base = (.02 + .075 * k) * corto; base = der > .5 ? ancho - base : base;
    float eje = base + corto * (sin(y * 4.6 - t * .22 + k * 1.9) * .055 * y + dir * (.16 * y * y * sin(t * .09 + k * 2.3) - .03));
    float grueso = corto * (.062 * pow(1. - y, .85) + .0015) * cerca, d = abs(q.x - eje) - grueso, x = (q.x - eje) / grueso * dir;
    float niebla = .004 + .011 * k, cuerpo = (1. - smoothstep(-niebla, niebla, d)) * smoothstep(1., .8, y);
    float volumen = sqrt(max(0., 1. - x * x));
    vec3 piel = mix(vec3(.006, .04, .055), vec3(.05, .22, .25), pow(max(0., .35 * volumen + .65 * x * volumen), 1.5) * cerca);
    piel *= .75 + .5 * ruido(vec3(q * 60., k));
    float paso = 34. * pow(y, .72) , hueco = length(vec2((x - .62) * 2.3, (fract(paso) - .5) * 2.));
    piel += vec3(.1, .3, .3) * (smoothstep(.75, .55, hueco) - smoothstep(.5, .3, hueco)) * volumen * cerca * .55;
    echar(c, piel, cuerpo * mix(.95, .6, k / 4.));
  }
  for (int i = 0; i < 2; i++) {
    vec2 z = q * (14. + 9. * float(i)) + vec2(sin(t * .1) * .6, t * (.10 + .05 * float(i))), id = floor(z), o = vec2(azar(id), azar(id + 7.));
    luz(c, vec3(.5, .8, .78), step(.72, azar(id + 3.)) * .3 * smoothstep(.06, 0., length(fract(z) - .2 - .6 * o)) * mix(.4, 1., lado));
  }` },
    // Claro de bosque: hojas en sombra alrededor, sol entre ellas y pocas luciérnagas.
    feerico: { escala: .7, cuadros: 30, codigo: `
  float r = q.x + q.y * .62;
  float haz = ruido(vec3(r * 4.5, 2., t * .03)) * ruido(vec3(r * 12., 8., t * .05));
  luz(c, vec3(.72, .68, .3), .32 * haz * smoothstep(.1, 1., p.y) * mix(.45, 1., lado));
  for (int capa = 0; capa < 3; capa++) {
    float k = float(capa), densidad = 15. - 3.5 * k, foco = .3 - .06 * k;
    vec2 z = (q + vec2(sin(t * .25 + q.y * 3. + k), cos(t * .2 + q.x * 3.)) * .0035 * (k + 1.)) * densidad / corto + k * 17.;
    vec2 id0 = floor(z);
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
      vec2 id = id0 + vec2(i, j), centro = id + .2 + .6 * vec2(azar(id), azar(id + 5.));
      vec2 en = (centro - k * 17.) * corto / densidad;
      float e = min(min(en.x, ancho - en.x), min(en.y, 1. - en.y) * 2.6) / corto;
      float esquina = length(vec2(min(en.x, ancho - en.x), 1. - en.y)) / corto;
      float hay = max(.1 - e, .27 - esquina) + (azar(id + 9.) - .5) * .09 - .02 * (2. - k);
      if (hay < 0.) continue;
      float g = azar(id + 13.) * 6.283 + sin(t * .3 + azar(id) * 6.) * .07;
      vec2 u = mat2(cos(g), -sin(g), sin(g), cos(g)) * (z - centro) / (.75 + .35 * azar(id + 2.));
      float largo = clamp(u.x + .5, 0., 1.), medio = .27 * sin(3.1416 * pow(largo, .75)), d = max(abs(u.y) - medio, abs(u.x) - .5);
      float hoja = 1. - smoothstep(-foco * .5, foco * .5, d);
      float nervio = smoothstep(.022, .0, abs(u.y)) + .5 * smoothstep(.1, .0, abs(fract((u.x - abs(u.y) * .8) * 9.) - .5)) ;
      vec3 verde = mix(vec3(.02, .05, .025), vec3(.08, .14, .055), .5 * azar(id + 21.) + .5 * smoothstep(-.2, .25, u.y)) * (1.25 - .3 * k);
      verde += vec3(.1, .13, .04) * nervio * .12 * (k < 1.5 ? 1. : 0.);
      echar(c, verde, hoja * (.5 - .07 * k));
    }
  }
  for (int i = 0; i < 8; i++) {
    float k = float(i), der = mod(k, 2.), x = (.03 + .16 * azar(vec2(k, 1.))) * corto + .035 * sin(t * .17 + k * 2.);
    vec2 en = vec2(der > .5 ? ancho - x : x, .15 + .7 * azar(vec2(k, 4.)) + .05 * sin(t * .13 + k * 5.));
    float d = length(q - en), late = pow(.5 + .5 * sin(t * .55 + k * 2.4), 4.);
    luz(c, vec3(.95, .88, .35), late * (.9 * smoothstep(.0035, .001, d) + .3 * exp(-d * 70.)));
  }` },
    // Carta celeste: nebulosa, estrellas, constelaciones en los lados y los círculos de un planisferio.
    estelar: { escala: 1, cuadros: 24, codigo: `
  vec2 giro = q + vec2(t * .0012, 0);
  float velo1 = nube(vec3(giro * 1.7 + nube(vec3(giro * 2., 3.)) * .9, t * .006));
  float via = exp(-pow((p.y - .25 - p.x * .5 + (velo1 - .5) * .5) * 3.2, 2.));
  luz(c, mix(vec3(.12, .12, .42), vec3(.38, .16, .46), smoothstep(.35, .7, velo1)), .62 * smoothstep(.38, .85, velo1) * mix(.35, 1., lado));
  luz(c, vec3(.3, .33, .62), .2 * via * nube(vec3(giro * 5., 9.)) * mix(.4, 1., lado));
  for (int i = 0; i < 3; i++) {
    float k = float(i), n = 16. + 15. * k;
    vec2 z = giro * n + k * 31., id = floor(z), o = .15 + .7 * vec2(azar(id), azar(id + 7.));
    float d = length(fract(z) - o) / n * tam.y, hay = step(.62 - .25 * via, azar(id + 3.));
    float late = .65 + .35 * sin(t * (.4 + azar(id + 5.)) + azar(id) * 40.);
    luz(c, mix(vec3(.75, .8, 1.), vec3(1., .86, .62), azar(id + 11.)), hay * late * (1. - .25 * k) * smoothstep(1.5 - .3 * k, .2, d) * mix(.35, 1., lado));
  }
  // Constelaciones: una estrella por celda, unida a algunas vecinas.
  float n = 6.5 / corto; vec2 z = giro * n, id0 = floor(z);
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec2 id = id0 + vec2(i, j), a = id + .18 + .64 * vec2(azar(id + 50.), azar(id + 57.));
    float da = length(z - a) / n * tam.y;
    luz(c, vec3(1., .9, .66), (smoothstep(2.4, .6, da) + .16 * exp(-da * .16)) * mix(.12, .95, lado));
    for (int v = 0; v < 2; v++) {
      vec2 od = id + (v == 0 ? vec2(1, 0) : vec2(azar(id + 90.) > .5 ? 1. : 0., 1)), b = od + .18 + .64 * vec2(azar(od + 50.), azar(od + 57.));
      float hay = step(.45, azar(id + 70. + float(v) * 9.)), viva = smoothstep(-.3, .5, sin(t * .09 + azar(id + 33.) * 6.3));
      vec2 ab = b - a; float s = clamp(dot(z - a, ab) / dot(ab, ab), 0., 1.);
      float dl = length(z - a - ab * s) / n * tam.y, hueco = smoothstep(.07, .12, s) * smoothstep(.93, .88, s);
      luz(c, vec3(.85, .78, .55), hay * viva * hueco * .42 * smoothstep(1.2, .2, dl) * lado);
    }
  }
  // Planisferio en una esquina, con sus graduaciones.
  vec2 o = q - vec2(ancho + .02, -.05); float r = length(o) / corto, ang = atan(o.y, o.x) + t * .004, px = 1. / tam.y / corto;
  float aros = 0.;
  for (int i = 0; i < 4; i++) aros += smoothstep(1.3 * px, .2 * px, abs(r - .3 - .09 * float(i)));
  aros += step(.57, r) * step(r, .585) * smoothstep(.12, .06, abs(fract(ang * 180. / 6.2832) - .5));
  aros += step(.39, r) * step(r, .57) * smoothstep(1.2 * px, .2 * px, abs(fract(ang * 12. / 6.2832) - .5) * 6.2832 / 12. * r);
  luz(c, vec3(.85, .76, .5), .15 * aros);
  // Muy de vez en cuando, una estrella fugaz por arriba.
  float turno = floor(t / 19.), u = fract(t / 19.) * 19.;
  if (u < 1.1) {
    vec2 ini = vec2(ancho * (.05 + .8 * azar(vec2(turno, 2.))), .98 - .1 * azar(vec2(turno, 5.))), dir = normalize(vec2(1., -.42));
    vec2 w = q - ini - dir * u * .55; float detras = -dot(w, dir), fuera = abs(w.x * dir.y - w.y * dir.x);
    luz(c, vec3(.9, .92, 1.), step(0., detras) * exp(-detras * 14.) * smoothstep(1.6 / tam.y, 0., fuera) * sin(u / 1.1 * 3.1416));
  }` },
    // Alas de dragón plegadas en los márgenes, a contraluz de un fuego que respira.
    draconico: { escala: .6, cuadros: 30, codigo: `
  float aliento = .5 + .5 * sin(t * .42), der = step(.5, p.x);
  float humo = nube(vec3(q * 2. + vec2(nube(vec3(q * 2., t * .04)), -t * .04), t * .03));
  luz(c, vec3(.75, .27, .06), (.12 + .1 * aliento) * exp(-p.y * 3.2) * mix(.3, 1., lado) * (.5 + humo));
  // La muñeca del ala queda arriba, fuera de la hoja; de ella salen los dedos.
  vec2 w = vec2(min(q.x, ancho - q.x), p.y - 1.) / vec2(corto, mix(1., corto, .35)) - vec2(-.05, .06);
  w += (nube(vec3(q * 1.6, 3. + der * 5.)) - .5) * .05;
  float r = length(w), abre = 1. + .07 * sin(t * .3 + der * .8);
  float a = atan(w.x, -w.y) / abre + .16 * r * r;
  vec4 dedo = vec4(.06, .27, .5, .78), largo = vec4(1.02, .9, .68, .46);
  float hueso = 9., membrana = 0., centro = 0.;
  for (int i = 0; i < 4; i++) {
    float grueso = .013 * (1. - .75 * r / largo[i]);
    hueso = min(hueso, max(abs(a - dedo[i]) * r - grueso, r - largo[i]));
    float antes = i == 0 ? -.2 : dedo[i - 1], tope = i == 0 ? 1.1 : largo[i - 1], x = (a - antes) / (dedo[i] - antes);
    if (x < 0. || x > 1.) continue;
    // Entre dedo y dedo la piel cuelga en arco.
    float filo = mix(tope, largo[i], x) - .17 * largo[i] * pow(sin(3.1416 * x), .8);
    membrana = 1. - smoothstep(-.012, .012, r - filo);
    centro = sin(3.1416 * x) * smoothstep(0., .35, r);
  }
  float vena = pow(1. - abs(nube(vec3(a * 9., r * 5. - a * 3., 2. + der)) * 2. - 1.), 9.);
  vec3 piel = mix(vec3(.05, .016, .01), vec3(.36, .115, .035), centro * (.45 + .4 * aliento) * smoothstep(.1, .9, r));
  piel *= .8 + .4 * nube(vec3(w * 14., 4.)); piel *= 1. - .5 * vena;
  float tenue = mix(.35, .85, lado);
  echar(c, piel, membrana * .72 * tenue);
  echar(c, vec3(.028, .012, .009), (1. - smoothstep(-.004, .005, hueso)) * .8 * tenue);
  luz(c, vec3(.8, .34, .1), .16 * exp(-abs(hueso - .003) * 240.) * membrana * tenue);
  echar(c, vec3(.2, .08, .045), .28 * smoothstep(.5, .85, humo) * mix(.3, 1., lado));
  for (int i = 0; i < 9; i++) {
    float k = float(i), vida = fract(t * (.022 + .012 * azar(vec2(k, 2.))) + azar(vec2(k, 8.)));
    float x = (.05 + .2 * azar(vec2(k, 1.)) + .02 * sin(t * .5 + k * 3.)) * corto;
    float d = length(q - vec2(mod(k, 2.) > .5 ? ancho - x : x, vida * 1.05));
    luz(c, vec3(1., .5, .14), sin(vida * 3.1416) * (.9 * smoothstep(.0026, .0008, d) + .16 * exp(-d * 90.)));
  }` },
  };
  // pase.js usa el mismo ruido y los mismos vértices.
  const VERTICES = "#version 300 es\nvoid main() { gl_Position = vec4(vec2(gl_VertexID % 2, gl_VertexID / 2) * 4. - 1., 0, 1); }";

  Object.assign(window, { SOMBRAS: COMUN, VERTICES });

  const magia = document.querySelector(".magia");
  if (!magia) return;
  const raiz = document.documentElement;
  const reducido = matchMedia("(prefers-reduced-motion: reduce)");
  const lienzo = document.createElement("canvas");
  // En equipos sin tarjeta gráfica no compensa: se quedan sin fondo vivo.
  const gl = lienzo.getContext("webgl2", { alpha: true, antialias: false, failIfMajorPerformanceCaveat: true, powerPreference: "low-power" });
  if (!gl) return;
  magia.append(lienzo);

  const programas = {};
  function programa(nombre) {
    if (nombre in programas) return programas[nombre];
    const p = gl.createProgram();
    for (const [tipo, codigo] of [[gl.VERTEX_SHADER, VERTICES], [gl.FRAGMENT_SHADER, `${COMUN}${ESCENAS[nombre].codigo}\n  salida = c;\n}`]]) {
      const pieza = gl.createShader(tipo);
      gl.shaderSource(pieza, codigo);
      gl.compileShader(pieza);
      gl.attachShader(p, pieza);
      if (!gl.getShaderParameter(pieza, gl.COMPILE_STATUS)) console.error(nombre, gl.getShaderInfoLog(pieza));
    }
    gl.linkProgram(p);
    const bien = gl.getProgramParameter(p, gl.LINK_STATUS);
    return (programas[nombre] = bien ? { p, tam: gl.getUniformLocation(p, "tam"), t: gl.getUniformLocation(p, "t") } : null);
  }

  const escena = () => (raiz.dataset.grimorio in ESCENAS ? raiz.dataset.grimorio : "atlas");
  const quieto = () => reducido.matches || "quieto" in raiz.dataset;
  let turno = 0;
  let ultimo = 0;
  let anterior = 0;
  let reloj = 40;
  let lentos = 0;

  function pintar() {
    const nombre = escena();
    const listo = programa(nombre);
    if (!listo) return;
    const { escala } = ESCENAS[nombre];
    const ancho = Math.max(1, Math.round(Math.min(innerWidth * escala, 1600 * escala)));
    const alto = Math.max(1, Math.round((ancho * innerHeight) / innerWidth));
    if (lienzo.width !== ancho || lienzo.height !== alto) Object.assign(lienzo, { width: ancho, height: alto });
    gl.viewport(0, 0, ancho, alto);
    gl.useProgram(listo.p);
    gl.uniform2f(listo.tam, ancho, alto);
    gl.uniform1f(listo.t, reloj);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  function seguir(ahora) {
    // Si el equipo va justo, el fondo se queda quieto.
    lentos = ahora - anterior > 45 && ahora - anterior < 500 ? lentos + 1 : Math.max(0, lentos - 1);
    anterior = ahora;
    if (lentos > 40) return;
    turno = requestAnimationFrame(seguir);
    const paso = ahora - ultimo;
    if (paso < 1000 / ESCENAS[escena()].cuadros - 2) return;
    reloj += Math.min(paso, 100) / 1000;
    ultimo = ahora;
    pintar();
  }
  function arrancar() {
    cancelAnimationFrame(turno);
    lentos = 0;
    pintar();
    if (!quieto()) turno = requestAnimationFrame(seguir);
  }
  new MutationObserver(arrancar).observe(raiz, { attributeFilter: ["data-grimorio", "data-quieto"] });
  reducido.addEventListener("change", arrancar);
  addEventListener("resize", pintar);
  lienzo.addEventListener("webglcontextlost", () => { cancelAnimationFrame(turno); lienzo.remove(); });
  arrancar();
})();
