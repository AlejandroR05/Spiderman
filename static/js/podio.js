(() => {
  const lienzos = [...document.querySelectorAll(".duelo-podio")];
  if (!lienzos.length) return;

  const reducir = matchMedia("(prefers-reduced-motion: reduce)");
  const rojo = "#eb3655";
  const azul = "#345fbc";
  const blanco = "#e9f6ff";
  const borde = "#0d152b";
  const colores = ["#54d48e", "#8c91ec", "#f2b767", "#e877c6"];
  const ojos = ["#ffe393", "#f2f4ff", "#b3f4ff", "#ffccf0"];
  const mascara = "M 0 -89 C -27 -88 -27 -60 -16 -47 Q 0 -35 16 -47 C 27 -60 27 -88 0 -89 Z";

  function forma(ctx, dibujo, color, contorno = true) {
    const ruta = new Path2D(dibujo);
    ctx.fillStyle = color;
    ctx.fill(ruta);
    if (contorno) {
      ctx.strokeStyle = borde;
      ctx.lineWidth = 3;
      ctx.stroke(ruta);
    }
    return ruta;
  }

  function linea(ctx, puntos, color, grosor) {
    ctx.beginPath();
    ctx.moveTo(...puntos[0]);
    for (const punto of puntos.slice(1)) ctx.lineTo(...punto);
    ctx.strokeStyle = color;
    ctx.lineWidth = grosor;
    ctx.stroke();
  }

  function elipse(ctx, x, y, rx, ry, color, giro = 0) {
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, giro, 0, 2 * Math.PI);
    ctx.fillStyle = color;
    ctx.fill();
  }

  function personaje(ctx, x, y, estilo, escala, brazo, giro = 0) {
    const heroe = estilo === -1;
    const traje = heroe ? rojo : colores[estilo];
    const extremidad = heroe ? azul : "#29365e";

    ctx.save();
    ctx.translate(x, y);
    ctx.scale(escala, escala);
    ctx.rotate(giro);

    if (estilo === 2) {
      for (const lado of [-1, 1]) {
        linea(ctx, [[lado * 12, -52], [lado * 40, -42], [lado * 44, -76]], "#96a9cd", 5);
        linea(ctx, [[lado * 12, -45], [lado * 41, -24], [lado * 51, -36]], "#7f94bc", 5);
      }
    }

    for (const lado of [-1, 1]) {
      const pierna = [[lado * 9, -29], [lado * 15, -13], [lado * 19, -4]];
      linea(ctx, pierna, borde, 14);
      linea(ctx, pierna, extremidad, 10);
      linea(ctx, [[lado * 19, -4], [lado * 24, -4]], traje, 8);

      const mano = [lado * (heroe ? 33 + brazo * 7 : 34), -34 - brazo * (lado === 1 ? 28 : 12)];
      const brazoPuntos = [[lado * 17, -56], [lado * 27, -47 - brazo * 8], mano];
      linea(ctx, brazoPuntos, borde, 12);
      linea(ctx, brazoPuntos, traje, 8);
    }

    forma(ctx, "M -17 -59 Q 0 -68 17 -59 Q 27 -48 15 -29 Q 0 -17 -15 -29 Q -27 -48 -17 -59 Z", extremidad);
    forma(ctx, "M -12 -59 Q 0 -63 12 -59 L 13 -42 Q 0 -28 -13 -42 Z", traje, false);

    if (heroe) {
      elipse(ctx, 0, -47, 3, 5, borde);
      for (const lado of [-1, 1]) {
        linea(ctx, [[0, -48], [lado * 5, -51], [lado * 8, -49]], borde, 1.6);
        linea(ctx, [[0, -46], [lado * 6, -46], [lado * 8, -43]], borde, 1.6);
        linea(ctx, [[0, -44], [lado * 5, -42], [lado * 7, -39]], borde, 1.6);
      }
    } else if (estilo === 0) {
      forma(ctx, "M -18 -68 L -26 -91 L -6 -83 L 19 -90 L 24 -70 Z", "#6952a0");
    } else if (estilo === 3) {
      forma(ctx, "M -18 -69 Q -38 -97 0 -81 Q 34 -100 21 -68 Z", "#443278");
    }

    const cabeza = forma(ctx, mascara, estilo === 1 ? "#20243b" : traje);
    if (heroe) {
      ctx.save();
      ctx.clip(cabeza);
      for (const lado of [-1, 0, 1]) {
        linea(ctx, [[0, -68], [lado * 20, -90]], "#70203a", 1);
        linea(ctx, [[0, -68], [lado * 21, -46]], "#70203a", 1);
      }
      linea(ctx, [[-23, -72], [0, -78], [23, -72]], "#70203a", 1);
      linea(ctx, [[-21, -58], [0, -61], [21, -58]], "#70203a", 1);
      ctx.restore();
    }

    for (const lado of [-1, 1]) {
      ctx.save();
      ctx.scale(lado, 1);
      forma(ctx, "M 3 -67 L 16 -74 Q 20 -64 13 -59 Q 7 -55 3 -67 Z", heroe ? blanco : ojos[estilo]);
      ctx.restore();
    }
    if (estilo === 1) linea(ctx, [[-10,-54],[-5,-50],[0,-54],[5,-50],[10,-54]], blanco, 2);
    ctx.restore();
  }

  const puestos = lienzos.map((lienzo) => Number(lienzo.dataset.puesto)).filter((puesto) => puesto > 1);
  const primero = Math.min(...puestos);
  const ultimo = Math.max(...puestos);
  const escenas = lienzos.map((lienzo) => {
    const puesto = Number(lienzo.dataset.puesto);
    return {
      lienzo,
      ctx: lienzo.getContext("2d"),
      puesto,
      villano: Number(lienzo.dataset.villano),
      esfuerzo: ultimo > primero ? (ultimo - puesto) / (ultimo - primero) : 0,
    };
  }).filter(({ctx}) => ctx);

  function escenario(escena, segundos) {
    const {ctx, puesto, villano, esfuerzo} = escena;
    const lider = puesto === 1;
    ctx.lineJoin = "round";
    ctx.lineCap = "round";

    const foco = ctx.createRadialGradient(160, 65, 5, 160, 87, 186);
    foco.addColorStop(0, lider ? "#562544" : "#24375e");
    foco.addColorStop(1, "#10172d");
    ctx.fillStyle = foco;
    ctx.fillRect(0, 0, 320, 176);
    forma(ctx, "M 0 147 H 320 V 176 H 0 Z", "#0e162b", false);
    linea(ctx, [[0, 147], [320, 147]], "#45577c", 1);

    if (lider) {
      elipse(ctx, 160, 153, 51, 7, "#090e20");
      const elevacion = Math.sin(segundos * 2.1) * 3;
      for (const lado of [-1, 1]) {
        linea(ctx, [[160, 101], [160 + lado * 94, 24]], "#ffd18c65", 1);
        linea(ctx, [[160, 121], [160 + lado * 125, 83]], "#ff8ca14d", 1);
        const estrella = [160 + lado * 79, 62 - lado * 12 + elevacion];
        linea(ctx, [[estrella[0] - 5, estrella[1]], [estrella[0] + 5, estrella[1]]], "#ffe4ba", 2);
        linea(ctx, [[estrella[0], estrella[1] - 5], [estrella[0], estrella[1] + 5]], "#ffe4ba", 2);
      }
      personaje(ctx, 160, 150 + elevacion, -1, 1.36, 1);
      return;
    }

    const tiempo = segundos % 7;
    const captura = .80 + 3.15 * esfuerzo;
    const red = Math.max(0, Math.min(1, (tiempo - captura) / .55));
    const intento = Math.max(0, Math.min(1, tiempo / captura));
    const resistencia = (1 - red) * Math.sin(tiempo * (4 + villano)) * (3 + 7 * esfuerzo);
    const xVillano = 231 + resistencia;
    const xHeroe = 83 + 11 * intento;
    const suelo = 149;
    elipse(ctx, xHeroe, 153, 32, 5, "#090e20");
    elipse(ctx, xVillano, 153, 35, 5, "#090e20");
    personaje(ctx, xHeroe, suelo, -1, .92, .42 + .55 * intento, .05);
    personaje(ctx, xVillano, suelo + red * 4, villano, 1.02, (1 - red) * .85, red * .20);

    if (tiempo > .24) {
      const alcance = 131 + (xVillano - 131) * intento;
      const onda = (1 - intento) * Math.sin(tiempo * 9) * 10;
      const medio = (xHeroe + 34 + alcance) / 2;
      linea(ctx, [[xHeroe + 34, 97], [medio, 88 + onda], [alcance, 101]], blanco, 1.7);
      if (red > 0) {
        ctx.save();
        ctx.globalAlpha = red;
        for (let i = 0; i < 4; i++) {
          ctx.beginPath();
          ctx.ellipse(xVillano, 94 + i * 10, 29 - i, 6, -.23, 0, Math.PI * 2);
          ctx.strokeStyle = blanco;
          ctx.lineWidth = 1.8;
          ctx.stroke();
        }
        ctx.restore();
      }
    }
  }

  const visibles = new Set();
  let animacion = 0;
  let ultimoDibujo = -Infinity;
  const porLienzo = new Map(escenas.map((escena) => [escena.lienzo, escena]));

  function arrancar() {
    if (reducir.matches || document.hidden || !visibles.size) {
      if (animacion) cancelAnimationFrame(animacion);
      animacion = 0;
    } else if (!animacion) {
      animacion = requestAnimationFrame(animar);
    }
  }

  function animar(ahora) {
    animacion = 0;
    if (ahora - ultimoDibujo >= 1000 / 20) {
      for (const escena of visibles) escenario(escena, ahora / 1000);
      ultimoDibujo = ahora;
    }
    arrancar();
  }

  for (const escena of escenas) escenario(escena, reducir.matches ? 5 : 0);

  if ("IntersectionObserver" in window) {
    const observador = new IntersectionObserver((entradas) => {
      for (const entrada of entradas) {
        const escena = porLienzo.get(entrada.target);
        if (entrada.isIntersecting) visibles.add(escena);
        else visibles.delete(escena);
      }
      arrancar();
    });
    for (const {lienzo} of escenas) observador.observe(lienzo);
  } else {
    for (const escena of escenas) visibles.add(escena);
    arrancar();
  }

  document.addEventListener("visibilitychange", arrancar);
  reducir.addEventListener?.("change", () => {
    if (reducir.matches) {
      for (const escena of escenas) escenario(escena, 5);
    }
    arrancar();
  });
})();
