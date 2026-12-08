(() => {
  const lienzo = document.querySelector("#spider-reto");
  const ctx = lienzo?.getContext("2d");
  if (!ctx) return;

  const alto = Number(lienzo.dataset.alto) || 1;
  const anchoBase = Number(lienzo.dataset.ancho) || 1;
  const borde = "#101323";
  const rojo = "#e63753";
  const azul = "#3164ac";
  const piso = 294;
  const reducirMovimiento = matchMedia("(prefers-reduced-motion: reduce)");

  function forma(trazo, color, grosor = 3) {
    const camino = new Path2D(trazo);
    ctx.fillStyle = color;
    ctx.fill(camino);
    if (grosor) {
      ctx.lineWidth = grosor;
      ctx.strokeStyle = borde;
      ctx.stroke(camino);
    }
    return camino;
  }

  function linea(a, b, ancho, color) {
    ctx.beginPath();
    ctx.moveTo(...a);
    ctx.lineTo(...b);
    ctx.strokeStyle = borde;
    ctx.lineWidth = ancho + 4;
    ctx.stroke();
    ctx.strokeStyle = color;
    ctx.lineWidth = ancho;
    ctx.stroke();
  }

  function brazo(hombro, codo, mano, ancho) {
    linea(hombro, codo, 16 * ancho, azul);
    linea(codo, mano, 12 * ancho, rojo);
  }

  function telarana(x, y, radio, paso, color) {
    ctx.strokeStyle = color;
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let i = 0; i < 12; i++) {
      const a = i * Math.PI / 6;
      ctx.moveTo(x, y);
      ctx.lineTo(x + Math.cos(a) * radio, y + Math.sin(a) * radio);
    }
    for (let r = paso; r < radio; r += paso) {
      ctx.moveTo(x + r, y);
      ctx.arc(x, y, r, 0, Math.PI * 2);
    }
    ctx.stroke();
  }

  const mascara = "M 0 -27 C -42 -27 -37 29 0 32 C 37 29 42 -27 0 -27 Z";
  const patas = new Path2D(
    "M 2 30 L 11 23 L 17 24 M 3 34 L 15 28 L 20 33 " +
    "M 3 39 L 15 38 L 20 46 M 3 43 L 12 48 L 15 55"
  );

  const noche = ctx.createLinearGradient(0, 300, 285, 0);
  noche.addColorStop(0, "#0b1224");
  noche.addColorStop(1, "#294680");

  function pintar(estado, delta) {
    const { avance, fase, asistida, segundosRonda } = estado;
    const activo = fase === "ejercicio";
    const t = segundosRonda + delta;
    const ciclo = t % 54;
    const movimiento = !activo ? "reposo"
      : ciclo < 14 ? "dominadas" : ciclo < 32 ? "flexiones" : "sentadillas";
    const ritmo = (1 - Math.cos(t * Math.PI / 1.2)) / 2;
    const f = activo ? (reducirMovimiento.matches ? .45 : ritmo) : 0;
    const ancho = anchoBase * (1 - .10 * avance);

    let x = 150;
    let y = piso - 184 * alto;
    let angulo = 0;

    if (movimiento === "dominadas") {
      y = 134 - 59 * f + (1 - alto) * 12;
    } else if (movimiento === "flexiones") {
      x = 270 - 163 * alto;
      y = 218 + 46 * f;
      angulo = -Math.atan2(265 - x, piso - y);
    } else if (movimiento === "sentadillas") {
      y += 49 * f;
    }

    const perfil = movimiento === "flexiones" ? .58 : 1;
    const cuerpo = ancho * perfil;
    const coseno = Math.cos(angulo);
    const seno = Math.sin(angulo);
    const punto = (dx, dy) => [
      x + dx * cuerpo * coseno - dy * alto * seno,
      y + dx * cuerpo * seno + dy * alto * coseno,
    ];

    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.fillStyle = noche;
    ctx.fillRect(0, 0, 300, 320);
    telarana(285, 20, 154, 23, "#9dc0fc50");
    forma("M 0 273 H 29 V 251 H 53 V 268 H 77 V 320 H 0 Z", "#111a33", 0);
    forma("M 234 320 V 253 H 256 V 234 H 276 V 267 H 300 V 320 Z", "#111a33", 0);
    forma("M 0 300 H 300 V 320 H 0 Z", "#101525", 0);

    if (movimiento === "dominadas") {
      linea([36, 63], [264, 63], 7, "#b7c8eb");
      if (asistida) {
        forma("M 104 274 H 196 V 299 H 104 Z", "#394e75", 2);
        forma("M 102 271 H 198 V 279 H 102 Z", "#6d89b5", 2);
      }
    }

    let brazoFrontal = null;
    for (const lado of [1, -1]) {
      const cadera = punto(lado * 18, 77);
      const hombro = punto(lado * 29, 6);
      let pie = [x + lado * 30 * ancho, piso];
      let rodilla = [x + lado * (28 + 14 * f) * ancho, (cadera[1] + piso) / 2];
      let codo = [x + lado * (42 + 8 * f) * ancho, y + 39 - 19 * f];
      let mano = [x + lado * (44 + 17 * f) * ancho, y + 70 - 56 * f];

      if (movimiento === "dominadas") {
        pie = [x + lado * 22 * ancho, asistida ? 268 : Math.min(piso, y + 159 * alto)];
        rodilla = [x + lado * 30 * ancho, (cadera[1] + pie[1]) / 2];
        mano = [x + lado * (30 + 25 * ancho), 63];
        codo = [mano[0] + lado * 15 * f, y - 30 + 43 * f];
      } else if (movimiento === "flexiones") {
        pie = [260 + lado * 5, piso - 3 - lado * 3];
        rodilla = [(cadera[0] + pie[0]) / 2, (cadera[1] + pie[1]) / 2];
        mano = [x + 5 + lado * 10, piso - 3 - lado * 4];
        codo = [mano[0] + 11 + 34 * f, (hombro[1] + mano[1]) / 2];
      }

      linea(cadera, rodilla, 21 * ancho, azul);
      linea(rodilla, pie, 15 * ancho, rojo);
      const punta = [pie[0] + (movimiento === "flexiones" ? 9 : lado * 8), pie[1]];
      linea(pie, punta, 9 * ancho, rojo);

      if (movimiento === "flexiones" && lado === -1) {
        brazoFrontal = [hombro, codo, mano];
      } else {
        brazo(hombro, codo, mano, ancho);
      }
    }

    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angulo);
    ctx.scale(cuerpo, alto);
    forma(
      "M -14 -10 Q -37 -10 -39 9 C -48 35 -36 64 -24 78 Q 0 91 24 78 " +
      "C 36 64 48 35 39 9 Q 37 -10 14 -10 Z",
      azul
    );
    const traje = forma(
      "M -14 -10 Q -29 -4 -31 15 Q -43 41 -24 68 Q 0 82 24 68 " +
      "Q 43 41 31 15 Q 29 -4 14 -10 Z",
      rojo
    );
    ctx.save();
    ctx.clip(traje);
    telarana(0, 18, 65, 11, "#4913278c");
    ctx.restore();
    forma("M -4 31 Q 0 27 4 31 L 5 45 Q 0 51 -5 45 Z", borde, 0);
    for (const lado of [-1, 1]) {
      ctx.save();
      ctx.scale(lado, 1);
      ctx.strokeStyle = borde;
      ctx.lineWidth = 2;
      ctx.stroke(patas);
      ctx.restore();
    }
    ctx.restore();

    if (brazoFrontal) brazo(...brazoFrontal, ancho);

    const cabeza = punto(0, -37);
    ctx.save();
    ctx.translate(...cabeza);
    ctx.rotate(angulo * .75);
    const cara = forma(mascara, rojo);
    ctx.save();
    ctx.clip(cara);
    telarana(0, 3, 42, 9, "#491327ad");
    ctx.restore();
    for (const lado of [-1, 1]) {
      ctx.save();
      ctx.scale(lado, 1);
      forma("M 4 3 Q 13 -4 24 -12 Q 28 6 17 17 Q 8 20 4 3 Z", "#fff7ed");
      ctx.restore();
    }
    ctx.restore();

    const gotas = activo ? 1 + Math.floor(avance * 5) : avance > 0 ? 2 : 0;
    for (let i = 0; i < gotas; i++) {
      const caida = (i * .24 + (activo && !reducirMovimiento.matches ? t * 1.2 : .2)) % 1;
      const lado = i % 2 ? -1 : 1;
      ctx.save();
      ctx.globalAlpha = 1 - .86 * caida;
      ctx.fillStyle = "#a1eaff";
      ctx.beginPath();
      ctx.ellipse(
        cabeza[0] + lado * (29 + 18 * caida), cabeza[1] - 8 + 31 * caida,
        2.4, 5, lado * -.45, 0, Math.PI * 2
      );
      ctx.fill();
      ctx.restore();
    }
  }

  let estado;
  let referencia = 0;
  let animacion = 0;
  let ultimoCuadro = -Infinity;
  let ultimaClave = "";

  function animar(ahora) {
    if (ahora - ultimoCuadro >= 1000 / 24) {
      pintar(estado, Math.max(0, (ahora - referencia) / 1000));
      ultimoCuadro = ahora;
    }
    animacion = requestAnimationFrame(animar);
  }

  window.dibujarSpiderReto = (datos) => {
    const avance = Math.max(0, Math.min(1, datos.avance));
    estado = { ...datos, avance };
    referencia = performance.now();
    const clave = [
      estado.fase, Math.floor(avance * 100), Math.floor(estado.segundosRonda), estado.asistida,
    ].join();

    if (estado.fase === "ejercicio" && !reducirMovimiento.matches) {
      if (!animacion) {
        pintar(estado, 0);
        animacion = requestAnimationFrame(animar);
      }
    } else {
      if (animacion) {
        cancelAnimationFrame(animacion);
        animacion = 0;
      }
      if (clave !== ultimaClave) pintar(estado, 0);
    }
    ultimaClave = clave;
  };

  window.dibujarSpiderReto({ avance: 0, fase: "listo", segundosRonda: 0, asistida: false });
})();