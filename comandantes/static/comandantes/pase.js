// Cambio de grimorio: cada uno llega a su manera. Un sombreador tapa la página, se cambia el estilo y la destapa.
(() => {
  if (!window.SOMBRAS) return;
  const DURACION = 1300;
  const CAMBIO = 0.52; // aquí la página está tapada del todo

  // `s` va de 0 a 1 mientras tapa; `d`, de 0 a 1 mientras destapa.
  const COMUN = window.SOMBRAS.replace("uniform float t;", "uniform float t, u;") + `
  float s = clamp(u / .48, 0., 1.), d = clamp((u - .56) / .44, 0., 1.);
  float lejos = length((p - .5) * vec2(ancho, 1.)) / length(vec2(ancho, 1.) * .5);
`;
  const PASES = {
    // La tinta empapa el papel y dibuja curvas de nivel.
    atlas: `
  float h = nube(vec3(q * 2.4, 3.)), f = s * 1.55 - (.62 * lejos + .75 * h) ;
  float cubre = max(smoothstep(0., .025, f), smoothstep(.9, 1., s)) * (1. - smoothstep(0., .45, d * 1.45 - (.55 * lejos + .5 * h)));
  float v = h * 16. + lejos * 5., g = fwidth(v), linea = 1. - smoothstep(.5, 1.6, abs(fract(v + .5) - .5) / g);
  vec3 papel = vec3(.91, .835, .68) * (.93 + .12 * nube(vec3(q * 7., 1.)));
  papel = mix(papel, vec3(.36, .23, .14), linea * .55 + .5 * exp(-max(f, 0.) * 22.) * (1. - smoothstep(.85, 1., s)));
  echar(c, vec3(.3, .18, .1), .35 * exp(min(f, 0.) * 26.) * step(f, 0.) * smoothstep(0., .1, s));
  echar(c, papel, cubre);`,
    // Arde de abajo arriba y queda ceniza.
    maldito: `
  float m = nube(vec3(q * 3., 2.)), fino = nube(vec3(q * 15., 5.));
  float f = s * 1.6 - (p.y * .72 + (m - .3) * 1.05 + (fino - .5) * .12 + .12);
  f = mix(f, 1., smoothstep(.93, 1., s));
  float antes = step(f, 0.), entra = smoothstep(0., .08, s);
  echar(c, vec3(.1, .045, .02), entra * antes * .85 * exp(f * 13.));
  vec3 ceniza = vec3(.035, .016, .013) + vec3(.05, .03, .025) * fino;
  float rescoldo = smoothstep(.5, .72, nube(vec3(q * 9., t * .9))) * exp(-max(f, 0.) * 3.5) * (1. - d);
  echar(c, ceniza + vec3(.95, .27, .05) * rescoldo * .75, 1. - antes);
  float lengua = nube(vec3(q.x * 9., q.y * 4.5 - t * 2.6, t * .9));
  float llama = smoothstep(.36, .75, lengua + .16 * exp(f * 9.)) * exp(f * 8.) * antes * entra;
  luz(c, mix(vec3(.9, .2, .03), vec3(1., .68, .25), llama), llama * .95);
  luz(c, vec3(1., .5, .14), entra * (1.1 * exp(-abs(f) * 130.) + .35 * exp(-abs(f) * 24.)) * (1. - smoothstep(.9, 1., s)));
  float r = d * 1.35 - m * 1.1 - .1 * fino + .05, queda = 1. - smoothstep(-.02, .02, r);
  c = mix(c, c * queda, step(.0001, d));
  luz(c, vec3(1., .36, .08), step(.0001, d) * .6 * exp(-abs(r) * 90.) * (1. - d));`,
    // El agua sube hasta ahogarla y luego se aclara.
    abisal: `
  float ola = .022 * sin(q.x * 5. + t * 4.6) + .012 * sin(q.x * 13. - t * 6.1) + .03 * (nube(vec3(q.x * 3., t * 1.3, 1.)) - .5);
  float nivel = s * s * (3. - 2. * s) * 1.2 - .08;
  float detras = nivel + .035 + ola * -1.1 - p.y, hondo = nivel + ola - p.y;
  echar(c, vec3(.1, .42, .45), .4 * smoothstep(0., .004, detras));
  float dentro = smoothstep(0., .004, hondo);
  float red = pow(1. - abs(ruido(vec3(q * 8. + ruido(vec3(q * 5., t)) * 1.6, t * 1.1)) * 2. - 1.), 5.);
  vec3 agua = mix(vec3(.07, .38, .42), vec3(.012, .085, .12), smoothstep(0., .75, hondo));
  agua += vec3(.2, .5, .48) * red * .3 * exp(-max(hondo, 0.) * 2.6);
  echar(c, agua, dentro * max(mix(.62, 1., smoothstep(0., .55, hondo)), smoothstep(.8, 1., s)));
  luz(c, vec3(.65, .95, .92), .6 * exp(-abs(hondo) * 210.));
  for (int i = 0; i < 3; i++) {
    float k = float(i), n = 11. + 8. * k;
    vec2 z = vec2(q.x * n + sin(q.y * 9. + t * 3. + k) * .25, q.y * n - t * (5. - k)), id = floor(z);
    vec2 o = z - id - .3 - .4 * vec2(azar(id), azar(id + 7.));
    float radio = .07 + .16 * azar(id + 11.), a = length(o);
    float bola = smoothstep(.035, 0., abs(a - radio)) * .55 + smoothstep(.06, 0., length(o - radio * vec2(-.35, .4))) ;
    luz(c, vec3(.55, .88, .86), step(.66, azar(id + 3.)) * bola * dentro * smoothstep(0., .1, hondo) * .6);
  }
  c *= 1. - smoothstep(0., 1., d * 1.9 - (1. - p.y) * .75 - .15 * red);`,
    // Tallos que se enroscan y se llenan de hojas; luego se abren desde el centro.
    feerico: `
  float cierra = s * 1.5, abre = d * 1.5;
  echar(c, vec3(.022, .06, .03), smoothstep(.35, .95, cierra - (1. - lejos) * .55) * (1. - smoothstep(0., .4, abre - lejos)));
  vec2 m = (p - .5) * vec2(ancho, 1.); float ang = atan(m.y, m.x), rr = length(m), largo = length(vec2(ancho, 1.)) * .5;
  for (int i = 0; i < 14; i++) {
    float k = float(i), giro = mod(k, 2.) < .5 ? 1. : -1.;
    float eje = k * .4488 + giro * (2.1 * rr + .25 * sin(rr * 9. + k * 2.)), da = abs(mod(ang - eje + 3.1416, 6.2832) - 3.1416) * rr;
    float punta = largo * (1. - 1.12 * smoothstep(0., .85, s - .07 * azar(vec2(k, 3.)))), crece = smoothstep(punta, punta + .22, rr);
    float grueso = (.003 + .009 * crece * smoothstep(0., .5, rr)) , cuerpo = smoothstep(grueso + .002, grueso - .001, da) * step(punta, rr);
    vec3 tallo = mix(vec3(.05, .1, .035), vec3(.24, .3, .12), smoothstep(grueso, 0., da));
    echar(c, tallo, cuerpo * (1. - smoothstep(0., .3, abre - lejos)));
  }
  for (int capa = 0; capa < 3; capa++) {
    float k = float(capa), densidad = 7.5 + 2.5 * k;
    vec2 z = q * densidad + k * 17., id0 = floor(z);
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
      vec2 id = id0 + vec2(i, j), centro = id + .2 + .6 * vec2(azar(id), azar(id + 5.)), en = (centro - k * 17.) / densidad;
      float cual = length((en / vec2(ancho, 1.) - .5) * vec2(ancho, 1.)) / largo;
      float talla = smoothstep(0., .4, cierra - (1. - cual) * .85 - .22 * azar(id + 9.)) * (1. - smoothstep(0., .4, abre - cual * .95 - .1 * azar(id + 3.)));
      if (talla < .02) continue;
      float g = azar(id + 13.) * 6.283 + (1. - talla) * 1.6;
      vec2 v = mat2(cos(g), -sin(g), sin(g), cos(g)) * (z - centro) / (1.45 * talla);
      float lar = clamp(v.x + .5, 0., 1.), dh = max(abs(v.y) - .29 * sin(3.1416 * pow(lar, .75)), abs(v.x) - .5);
      vec3 verde = mix(vec3(.03, .075, .035), vec3(.13, .23, .08), .55 * azar(id + 21.) + .45 * smoothstep(-.2, .25, v.y));
      verde += vec3(.1, .13, .04) * (smoothstep(.02, 0., abs(v.y)) * .6 + .2 * smoothstep(.12, 0., abs(fract((v.x - abs(v.y) * .8) * 8.) - .5)));
      verde *= .72 + .28 * smoothstep(0., -.09, dh);
      echar(c, verde, smoothstep(.012, -.012, dh));
    }
  }`,
    // Cae la noche y las estrellas giran dejando su estela.
    estelar: `
  float n = nube(vec3(q * 2.6, 4.)), f = s * 1.7 - (1. - lejos) * .75 - n * .75;
  float noche = max(smoothstep(0., .3, f), smoothstep(.9, 1., s)) * (1. - smoothstep(0., .5, d * 1.5 - lejos * .6 - n * .4));
  vec3 cielo = vec3(.05, .06, .15) + vec3(.16, .1, .3) * smoothstep(.45, .8, nube(vec3(q * 2.1, 8.)));
  echar(c, cielo, noche);
  vec2 m = q - vec2(ancho * .5, .56); float rr = length(m), ang = atan(m.y, m.x) / 6.2832 + .5;
  for (int i = 0; i < 2; i++) {
    float k = float(i), z = rr * (46. + 27. * k), id = floor(z), medio = abs(fract(z) - .5);
    for (int j = 0; j < 3; j++) {
      float w = float(j), a0 = azar(vec2(id, 3. + k * 9. + w)), estela = (.03 + .17 * azar(vec2(id, 5. + w))) * smoothstep(.1, .9, s) * (1. - .85 * d);
      float da = fract(a0 + u * (.32 + .1 * k) - ang), cola = step(da, estela) * (1. - da / max(estela, .001));
      float brillo = cola * smoothstep(.34, .06, medio) * step(.35, azar(vec2(id, 7. + w + k)));
      luz(c, mix(vec3(.7, .78, 1.), vec3(1., .86, .6), azar(vec2(id, 11. + w))), brillo * noche * .75);
    }
  }`,
    // Un zarpazo la rasga y por las heridas asoma el fuego.
    draconico: `
  vec2 m = (p - .5) * vec2(ancho, 1.); float medida = max(.62, ancho * .6);
  vec2 v = mat2(.82, .57, -.57, .82) * m; v.x += .16 * v.y * v.y;
  float grieta = (nube(vec3(q * 9., 2.)) - .5) * .055 + (nube(vec3(q * 28., 6.)) - .5) * .02;
  float cerca = 9.;
  for (int i = 0; i < 4; i++) {
    float k = float(i), nace = .05 + .07 * k, baja = smoothstep(nace, nace + .3, s), eje = (k - 1.5) * .25 * medida;
    float y = v.y + .06 * k - .06, largo = .66 - .07 * abs(k - 1.5), tramo = clamp((largo - y) / (2. * largo), 0., 1.);
    float ancha = .05 * medida * pow(max(0., sin(3.1416 * pow(tramo, .8))), .7) * smoothstep(0., .25, baja * 1.25 - tramo);
    ancha += 1.1 * pow(smoothstep(.45, 1., s), 2.4) - .012;
    cerca = min(cerca, abs(v.x - eje) - ancha);
  }
  cerca += grieta; cerca = mix(cerca, -1., smoothstep(.95, 1., s));
  float calor = nube(vec3(q.x * 4., q.y * 3. - t * 1.5, t * .6));
  vec3 fuego = mix(vec3(.13, .035, .012), vec3(.85, .33, .06), smoothstep(.38, .78, calor));
  fuego = mix(fuego, vec3(.1, .045, .022), .85 * smoothstep(0., .5, d));
  echar(c, vec3(.03, .012, .006), .75 * exp(-max(cerca, 0.) * 34.));
  echar(c, fuego, smoothstep(.003, -.003, cerca));
  luz(c, vec3(1., .5, .16), .95 * exp(-abs(cerca) * 120.) + .22 * exp(-abs(cerca) * 22.) * (1. - d));
  float r = d * 1.4 - nube(vec3(q * 3.4, 7.)) * 1.05 - .15 * p.y, queda = 1. - smoothstep(-.03, .03, r);
  c = mix(c, c * queda, step(.0001, d));
  luz(c, vec3(1., .45, .1), step(.0001, d) * .45 * exp(-abs(r) * 60.) * (1. - d));`,
  };

  let lienzo;
  let gl;
  const programas = {};
  // Compilar tarda: se encarga al mirar el lomo y se recoge al pulsarlo, sin parar la página.
  function preparar(libro) {
    if (!lienzo) {
      lienzo = document.createElement("canvas");
      lienzo.className = "pase";
      lienzo.setAttribute("aria-hidden", "true");
      gl = lienzo.getContext("webgl2", { alpha: true, antialias: false, failIfMajorPerformanceCaveat: true });
      lienzo.addEventListener("webglcontextlost", () => { gl = null; });
    }
    if (!gl || libro in programas) return;
    const p = (programas[libro] = gl.createProgram());
    for (const [tipo, codigo] of [[gl.VERTEX_SHADER, window.VERTICES], [gl.FRAGMENT_SHADER, `${COMUN}${PASES[libro]}\n  salida = min(c, vec4(1));\n}`]]) {
      const pieza = gl.createShader(tipo);
      gl.shaderSource(pieza, codigo);
      gl.compileShader(pieza);
      gl.attachShader(p, pieza);
    }
    gl.linkProgram(p);
  }

  // Devuelve false si aquí no se puede, y entonces lo cambia grimorio.js.
  function pasar(libro, cambiar) {
    preparar(libro);
    if (!gl || lienzo.isConnected) return false;
    const p = programas[libro];
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) return false;
    const [tam, t, paso] = ["tam", "t", "u"].map((nombre) => gl.getUniformLocation(p, nombre));
    const escala = Math.min(1, 1400 / innerWidth);
    Object.assign(lienzo, { width: Math.round(innerWidth * escala), height: Math.round(innerHeight * escala) });
    let u = 0;
    let anterior = 0;
    let hecho = false;
    function cuadro(ahora) {
      // Si un cuadro tarda, se alarga en vez de saltar.
      u += Math.min(anterior ? ahora - anterior : 0, 40) / DURACION;
      anterior = ahora;
      if (u >= CAMBIO && !hecho) { hecho = true; cambiar(); }
      if (u >= 1 || !gl) {
        if (!hecho) cambiar();
        return lienzo.remove();
      }
      gl.viewport(0, 0, lienzo.width, lienzo.height);
      gl.useProgram(p);
      gl.uniform2f(tam, lienzo.width, lienzo.height);
      gl.uniform1f(t, 20 + (u * DURACION) / 1000);
      gl.uniform1f(paso, u);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      requestAnimationFrame(cuadro);
    }
    document.body.append(lienzo);
    requestAnimationFrame(cuadro);
    return true;
  }
  window.Pase = { preparar, pasar };
})();
