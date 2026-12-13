document.querySelectorAll("#spider-reto, [data-spider-progreso]").forEach((lienzo) => {
  const ctx = lienzo.getContext("2d");
  if (!ctx) return;

  const alto = Number(lienzo.dataset.alto) || 1;
  const ancho = Number(lienzo.dataset.ancho) || 1;
  const definicion = Math.max(0, Math.min(1, Number(lienzo.dataset.definicion ?? .32)));
  const hombroX = 29 + 2.5 * definicion;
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

  function segmento(a, b, inicio, volumen, fin, color, luz) {
    const dx = b[0] - a[0];
    const dy = b[1] - a[1];
    const largo = Math.hypot(dx, dy);
    ctx.save();
    ctx.translate(...a);
    ctx.rotate(Math.atan2(dy, dx));

    forma(
      `M -2 ${-inicio} C ${largo * .16} ${-volumen} ${largo * .38} ${-volumen} ${largo * .53} ${-volumen * .88}
       Q ${largo * .81} ${-fin} ${largo} ${-fin} Q ${largo + 4} 0 ${largo} ${fin}
       Q ${largo * .77} ${fin} ${largo * .52} ${volumen * .86}
       C ${largo * .32} ${volumen} ${largo * .12} ${volumen} -2 ${inicio} Q -7 0 -2 ${-inicio} Z`,
      color, 2.7
    );
    forma(
      `M ${largo * .12} ${-volumen * .48} Q ${largo * .39} ${-volumen * .95} ${largo * .69} ${-volumen * .5}
       Q ${largo * .43} ${-volumen * .24} ${largo * .12} ${-volumen * .48} Z`,
      luz, 0
    );
    ctx.restore();
  }

  function brazo(hombro, codo, mano, ancho) {
    segmento(hombro, codo, 8 * ancho, (9.1 + 3.8 * definicion) * ancho, 6.1 * ancho,
      azul, "rgba(139, 196, 251, .44)");
    segmento(codo, mano, 5.9 * ancho, (7 + 1.9 * definicion) * ancho, 4.9 * ancho,
      rojo, "rgba(255, 165, 169, .42)");
  }

  function dibujarAgua(hombro, cabeza, ancho, sorbo) {
    const inclinacion = 1.05;
    const manoBaja = [hombro[0] + 16 * ancho, hombro[1] + 65];
    const manoAlta = [
      cabeza[0] + 13 + 33 * Math.sin(inclinacion),
      cabeza[1] + 22 + 33 * Math.cos(inclinacion),
    ];
    const mano = [
      manoBaja[0] + (manoAlta[0] - manoBaja[0]) * sorbo,
      manoBaja[1] + (manoAlta[1] - manoBaja[1]) * sorbo,
    ];
    const codo = [hombro[0] + (16 + 10 * sorbo) * ancho, hombro[1] + 39 - 28 * sorbo];
    brazo(hombro, codo, mano, ancho);

    ctx.save();
    ctx.translate(...mano);
    ctx.rotate(-inclinacion * sorbo);
    forma("M -6 -28 H 6 V -21 Q 13 -17 13 -11 V 18 Q 13 22 8 22 H -8 Q -13 22 -13 18 V -11 Q -13 -17 -6 -21 Z", "#2aaedb", 2);
    forma("M -6 -34 H 6 V -27 H -6 Z", "#f1f9ff", 2);
    forma("M -9 -10 H 9 V 7 H -9 Z", "#c5f3ff", 0);
    forma("M 1 -8 Q 6 -2 5 1 Q 4 5 1 5 Q -3 5 -3 1 Q -3 -2 1 -8 Z", "#2280bf", 0);
    linea([-10, 7], [-3, 7], 8, rojo);
    ctx.restore();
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

  const noche = ctx.createLinearGradient(0, 312, 285, 0);
  noche.addColorStop(0, "#0b1224");
  noche.addColorStop(.64, "#233d68");
  noche.addColorStop(1, "#442944");

  function torso() {
    const hombros = 39 + 3.2 * definicion;
    const pecho = 30 + 2.5 * definicion;
    forma(
      `M -13 -13 Q -23 -9 -29 -9 C ${-hombros} -7 ${-hombros} 1 ${-hombros} 13
       C ${-hombros} 32 -30 44 -28 58 Q -26 71 -20 78 Q 0 85 20 78
       Q 26 71 28 58 C 30 44 ${hombros} 32 ${hombros} 13
       C ${hombros} 1 ${hombros} -7 29 -9 Q 23 -9 13 -13 Z`,
      azul
    );

    const rojoTraje = ctx.createLinearGradient(0, -11, 0, 75);
    rojoTraje.addColorStop(0, "#f75067");
    rojoTraje.addColorStop(1, "#c62751");
    const traje = forma(
      `M -13 -12 Q -22 -8 -26 -4 C ${-pecho} 0 ${-pecho} 14 ${-pecho + 3} 27
       Q -22 47 -22 61 Q -22 71 0 75 Q 22 71 22 61 Q 22 47 ${pecho - 3} 27
       C ${pecho} 14 ${pecho} 0 26 -4 Q 22 -8 13 -12 Z`,
      rojoTraje
    );
    ctx.save();
    ctx.clip(traje);
    telarana(0, 12, 70, 12, "#57162d69");
    for (const lado of [-1, 1]) {
      ctx.save();
      ctx.scale(lado, 1);
      forma("M 4 9 Q 14 3 25 10 Q 27 18 24 23 Q 14 29 4 20 Z",
        "rgba(255, 166, 178, .17)", 0);
      forma("M 5 23 Q 15 28 25 23 Q 23 28 18 29 Q 12 28 5 25 Z",
        "rgba(82, 13, 41, .32)", 0);

      for (let fila = 0; fila < 3; fila++) {
        const y = 37 + fila * 9.3;
        const anchoAbdominal = 15 - fila * 1.15;
        forma(
          `M 2 ${y} Q 8 ${y - 1.7} ${anchoAbdominal} ${y + 1.4}
           Q ${anchoAbdominal + 1.4} ${y + 5} ${anchoAbdominal - 1.2} ${y + 8}
           Q 8 ${y + 9} 2 ${y + 7} Z`,
          `rgba(91, 13, 38, ${.26 + .37 * definicion})`, 0
        );
        forma(
          `M 3.4 ${y + 1.1} Q 8 ${y} ${anchoAbdominal - 1} ${y + 2.1}
           Q ${anchoAbdominal - 2} ${y + 6} 3.4 ${y + 5.6} Z`,
          `rgba(255, 125, 140, ${.20 + .32 * definicion})`, 0
        );
      }
      ctx.restore();
    }
    ctx.restore();

    ctx.save();
    ctx.scale(.64, .60);
    forma("M -4 31 Q 0 27 4 31 L 5 45 Q 0 51 -5 45 Z", borde, 0);
    for (const lado of [-1, 1]) {
      ctx.save();
      ctx.scale(lado, 1);
      ctx.strokeStyle = borde;
      ctx.lineWidth = 2.6;
      ctx.stroke(patas);
      ctx.restore();
    }
    ctx.restore();
  }

  function pintar(estado, delta) {
    const { avance, fase, asistida, segundosRonda } = estado;
    const activo = fase === "ejercicio";
    const descansando = fase === "descanso";
    const segundosPausa = descansando ? (performance.now() - inicioDescanso) / 1000 : 0;
    const vueltaAgua = segundosPausa % 18;
    const subir = Math.min(1, vueltaAgua / .7);
    const bajar = Math.max(0, Math.min(1, (4.7 - vueltaAgua) / .9));
    const postura = Math.min(subir, bajar);
    const sorbo = reducirMovimiento.matches ? .78 : postura ** 2 * (3 - 2 * postura);
    const t = segundosRonda + delta;
    const ciclo = t % 54;
    const movimiento = !activo ? "reposo"
      : ciclo < 14 ? "dominadas" : ciclo < 32 ? "flexiones" : "sentadillas";
    const ritmo = (1 - Math.cos(t * Math.PI / 1.2)) / 2;
    const f = activo ? (reducirMovimiento.matches ? .45 : ritmo) : 0;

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
    } else if (descansando && !reducirMovimiento.matches) {
      y += 1.4 * (1 - Math.cos(segundosPausa * Math.PI / 2));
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
      const hombro = punto(lado * hombroX, 6);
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
      } else if (!descansando || lado !== 1) {
        brazo(hombro, codo, mano, ancho);
      }
    }

    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angulo);
    ctx.scale(cuerpo, alto);
    torso();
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

    if (descansando) dibujarAgua(punto(hombroX, 6), cabeza, ancho, sorbo);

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
  let inicioDescanso = 0;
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

  function actualizar(datos) {
    const avance = Math.max(0, Math.min(1, datos.avance));
    referencia = performance.now();
    if (datos.fase === "descanso" && estado?.fase !== "descanso") {
      inicioDescanso = referencia;
    }
    estado = { ...datos, avance };
    const clave = [
      estado.fase, Math.floor(avance * 100), Math.floor(estado.segundosRonda), estado.asistida,
    ].join();

    const faseAnimada = estado.fase === "ejercicio" || estado.fase === "descanso";
    if (faseAnimada && !reducirMovimiento.matches) {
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
  }

  if (lienzo.id === "spider-reto") window.dibujarSpiderReto = actualizar;
  actualizar({ avance: 0, fase: "listo", segundosRonda: 0, asistida: false });
});
