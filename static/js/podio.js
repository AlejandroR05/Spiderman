(() => {
  const lienzos = [...document.querySelectorAll(".duelo-podio")];
  if (!lienzos.length) return;

  const reducir = matchMedia("(prefers-reduced-motion: reduce)");
  const rojo = "#eb3655";
  const azul = "#345fbc";
  const blanco = "#e9f6ff";
  const borde = "#0d152b";
  const trajes = {
    spider: {pecho: rojo, piernas: azul, cara: rojo, ojos: blanco},
    duende: {pecho: "#7854aa", piernas: "#4a336e", cara: "#78dc61", ojos: "#ffe388"},
    arena: {pecho: "#7d9264", piernas: "#926845", cara: "#eabc84", ojos: "#5b3d28"},
    octopus: {pecho: "#719978", piernas: "#283d46", cara: "#e4ac83", ojos: "#baf5ff"},
    venom: {pecho: "#424665", piernas: "#252b45", cara: "#25283e", ojos: blanco},
  };

  const luces = {
    spider: "#562544",
    duende: "#253d48",
    arena: "#5b432e",
    octopus: "#264c52",
    venom: "#382f54",
  };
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

  function personaje(ctx, x, y, estilo, escala, gesto, giro = 0, vencido = 0) {
    const traje = trajes[estilo];
    const heroe = estilo === "spider";

    ctx.save();
    ctx.translate(x, y);
    ctx.scale(escala, escala);
    ctx.rotate(giro);

    if (estilo === "octopus") {
      for (const lado of [-1, 1]) {
        const punta = -81 + 69 * vencido;
        linea(ctx, [[lado * 11, -51], [lado * 38, -43], [lado * 48, punta]], "#bacadb", 5);
        linea(ctx, [[lado * 9, -48], [lado * 40, -20], [lado * 51, -40 + 34 * vencido]], "#8295b8", 5);
        elipse(ctx, lado * 48, punta, 5, 4, "#ccd8e8");
        linea(ctx, [[lado * 48, punta], [lado * 52, punta - 5]], "#f3ba75", 2);
      }
    }

    for (const lado of [-1, 1]) {
      const pierna = [[lado * 9, -29], [lado * 15, -13], [lado * 19, -4]];
      linea(ctx, pierna, borde, 14);
      linea(ctx, pierna, traje.piernas, 10);
      linea(ctx, [[lado * 19, -4], [lado * 24, -4]], traje.pecho, 8);

      const mano = estilo === "venom" && vencido > .35
        ? [lado * 19, -67]
        : [lado * (heroe ? 33 + gesto * 7 : 34), -34 - gesto * (lado === 1 ? 28 : 12)];
      const brazo = [[lado * 17, -56], [lado * 29, -47 - gesto * 8], mano];
      linea(ctx, brazo, borde, 12);
      linea(ctx, brazo, traje.pecho, 8);

      if (estilo === "arena") {
        elipse(ctx, mano[0], mano[1], 8, 7, "#c79364");
        elipse(ctx, mano[0] - 2, mano[1] - 2, 4, 3, "#efc190");
      }
    }

    const pecho = forma(ctx,
      "M -17 -59 Q 0 -68 17 -59 Q 27 -48 15 -29 Q 0 -17 -15 -29 Q -27 -48 -17 -59 Z",
      traje.piernas);
    forma(ctx, "M -13 -59 Q 0 -63 13 -59 L 15 -39 Q 0 -28 -15 -39 Z", traje.pecho, false);
    if (estilo === "arena") {
      ctx.save();
      ctx.clip(pecho);
      for (const altura of [-58, -48, -38]) {
        linea(ctx, [[-19, altura], [19, altura]], "#315a47", 4);
      }
      ctx.restore();
    }

    if (heroe || estilo === "venom") {
      const insignia = heroe ? borde : blanco;
      elipse(ctx, 0, -47, 3, 5, insignia);
      for (const lado of [-1, 1]) {
        linea(ctx, [[0, -48], [lado * 6, -52], [lado * 9, -49]], insignia, 1.6);
        linea(ctx, [[0, -46], [lado * 7, -46], [lado * 9, -43]], insignia, 1.6);
        linea(ctx, [[0, -44], [lado * 6, -42], [lado * 8, -38]], insignia, 1.6);
      }
    } else if (estilo === "duende") {
      forma(ctx, "M -25 -61 L -27 -84 L -10 -82 Q 10 -106 33 -92 Q 20 -88 16 -76 L 25 -61 Z", "#8062ae");
    }

    const cabeza = forma(ctx, mascara, traje.cara);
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
    } else if (estilo === "arena" || estilo === "octopus") {
      forma(ctx, "M -21 -72 Q -22 -88 0 -88 Q 18 -89 22 -75 Q 6 -82 -1 -77 Q -13 -76 -21 -72 Z",
        estilo === "arena" ? "#704f38" : "#3d2a2d");
    }

    for (const lado of [-1, 1]) {
      ctx.save();
      ctx.scale(lado, 1);
      if (estilo === "octopus") {
        elipse(ctx, 9, -67, 8, 6, borde);
        elipse(ctx, 9, -67, 5.5, 3.5, traje.ojos);
      } else if (estilo === "arena") {
        linea(ctx, [[5, -69], [14, -72]], borde, 2);
        elipse(ctx, 10, -64, 2.6, 2.6, traje.ojos);
      } else {
        forma(ctx, estilo === "venom"
          ? "M 3 -65 L 18 -80 Q 22 -70 15 -59 Q 8 -56 3 -65 Z"
          : "M 3 -67 L 16 -74 Q 20 -64 13 -59 Q 7 -55 3 -67 Z", traje.ojos);
      }
      ctx.restore();
    }

    if (estilo === "venom") {
      forma(ctx, "M -14 -56 Q 0 -43 13 -56 Q 3 -37 -8 -46 Z", "#111625");
      linea(ctx, [[-10,-54],[-6,-48],[0,-53],[5,-47],[10,-54]], blanco, 2);
      if (vencido < .6) forma(ctx, "M 1 -48 Q 7 -37 19 -42 Q 15 -32 6 -36 Z", "#e56c93", false);
    } else if (!heroe) {
      linea(ctx, [[-6, -51], [0, -49], [6, -51]], borde, 1.7);
    }
    ctx.restore();
  }

  const limitar = (n) => Math.max(0, Math.min(1, n));

  function telarana(ctx, a, b, onda = 0) {
    const medio = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 7 + onda];
    linea(ctx, [a, medio, b], blanco, 1.8);
  }

  function destello(ctx, x, y, progreso, color) {
    if (progreso <= 0 || progreso >= 1) return;
    ctx.save();
    ctx.globalAlpha = 1 - progreso;
    for (let i = 0; i < 6; i++) {
      const angulo = i * Math.PI / 3;
      const radio = 5 + progreso * 25;
      linea(ctx, [
        [x + Math.cos(angulo) * radio, y + Math.sin(angulo) * radio],
        [x + Math.cos(angulo) * (radio + 5), y + Math.sin(angulo) * (radio + 5)],
      ], color, 2);
    }
    ctx.restore();
  }

  function dueloDuende(ctx, tiempo, captura, esfuerzo, mano) {
    const caida = limitar((tiempo - captura) / .85);
    const vuelo = limitar(tiempo / .7) * (38 + 9 * esfuerzo);
    const x = 224 + 10 * Math.sin(Math.min(tiempo, captura) * 2.9);
    const altura = 147 - vuelo;
    const xTabla = x - 45 * caida;
    const yTabla = altura + 25 * caida;

    ctx.save();
    ctx.translate(xTabla, yTabla);
    ctx.rotate(.07 * Math.sin(tiempo * 4) + .63 * caida);
    forma(ctx, "M -44 2 L -24 -8 L -10 -6 L 0 -12 L 11 -6 L 25 -8 L 43 2 L 23 7 H -24 Z", "#8898cc");
    linea(ctx, [[-20, 6], [0, 10], [20, 6]], "#90eaff", 2.5);
    ctx.restore();

    const xDuende = x + 23 * caida;
    const yDuende = altura + (147 - altura) * caida ** 2;
    personaje(ctx, xDuende, yDuende, "duende", 1.02, 1 - caida * .6, -caida * .52);
    if (tiempo > .25 && caida < 1) {
      const alcance = limitar(tiempo / captura);
      telarana(ctx, mano, [mano[0] + (xTabla - mano[0]) * alcance, mano[1] + (yTabla - mano[1]) * alcance]);
    }
    destello(ctx, xDuende, 142, limitar((tiempo - captura - .65) / .6), "#ffe398");
  }

  function dueloArena(ctx, tiempo, captura, esfuerzo, mano) {
    const deshacer = limitar((tiempo - captura) / .95);
    const x = 231 - (1 - deshacer) * Math.sin(tiempo * 4) * (5 + 11 * esfuerzo);
    const suelo = 148;
    if (deshacer < 1) {
      ctx.save();
      ctx.globalAlpha = 1 - deshacer;
      personaje(ctx, x, suelo, "arena", 1.05 - deshacer * .45, .65, deshacer * .14);
      ctx.restore();
    }

    if (deshacer > 0) {
      ctx.save();
      ctx.globalAlpha = deshacer;
      forma(ctx, "M 190 149 Q 202 143 213 133 Q 223 123 232 132 Q 243 135 254 142 Q 268 144 275 149 Z", "#b47a4b");
      linea(ctx, [[208, 145], [219, 137], [233, 137], [251, 146]], "#ebbd83", 2);
      ctx.restore();
    }

    const coloresArena = ["#ffcd88", "#bd8b5c", "#e4a86f"];
    for (let i = 0; i < 21; i++) {
      const n = (i * 19 % 23) / 22;
      const vuelo = (tiempo * (deshacer ? .85 : .48) + i * .13) % 1;
      const px = x - 37 + n * 75 + (deshacer ? (n - .5) * vuelo * 40 : 0);
      const py = suelo - (deshacer ? 68 : 29) * (1 - vuelo) + (i % 4) * 2;
      ctx.globalAlpha = (1 - vuelo) * (deshacer ? .90 : .55);
      elipse(ctx, px, py, 1.5 + i % 3, 1.5, coloresArena[i % coloresArena.length]);
    }
    ctx.globalAlpha = 1;
    if (tiempo > .25 && deshacer < .6) {
      const alcance = limitar(tiempo / captura);
      telarana(ctx, mano, [mano[0] + (x - mano[0]) * alcance, 101], Math.sin(tiempo * 7) * (1 - alcance) * 7);
    }
  }

  function dueloOctopus(ctx, tiempo, captura, esfuerzo, mano) {
    const caida = limitar((tiempo - captura) / .62);
    const x = 228 + (1 - caida) * Math.sin(tiempo * 4.8) * (5 + 8 * esfuerzo);
    personaje(ctx, x, 148 + caida * 4, "octopus", 1, .5 - caida * .4, caida * .12, caida);
    if (tiempo <= .25) return;
    const alcance = limitar(tiempo / captura);
    const punta = mano[0] + (x - mano[0]) * alcance;
    telarana(ctx, mano, [punta - 12 * alcance, 77 + 58 * caida], -4);
    telarana(ctx, mano, [punta + 32 * alcance, 83 + 54 * caida], 5);
    if (caida > 0) {
      linea(ctx, [[x - 40, 132], [x, 141], [x + 40, 132]], blanco, 2);
      linea(ctx, [[x - 37, 140], [x + 37, 136]], blanco, 2);
    }
    destello(ctx, x + 38, 139, limitar((tiempo - captura) / .65), "#a4e8ff");
  }

  function dueloVenom(ctx, tiempo, captura, esfuerzo, mano) {
    const temblor = limitar((tiempo - captura) / .76);
    const x = 230 + 12 * temblor + (1 - temblor) * Math.sin(tiempo * 4) * (3 + 9 * esfuerzo);
    const y = 148 + temblor * 4;
    personaje(ctx, x, y, "venom", 1.10 - .14 * temblor, .70, temblor * .33, temblor);

    ctx.save();
    ctx.translate(142, 106);
    elipse(ctx, 0, 0, 11, 19, "#8b8da8");
    elipse(ctx, 1, 0, 6, 12, "#b7bcda");
    linea(ctx, [[-2, 18], [-3, 34], [10, 34]], "#7b8cae", 3);
    ctx.restore();

    const desdeGolpe = tiempo - captura;
    if (desdeGolpe < 0 || desdeGolpe > 1.7) return;
    if (desdeGolpe < .23) {
      linea(ctx, [mano, [134, 102]], "#d2aaff", 4);
      destello(ctx, 142, 102, desdeGolpe / .23, blanco);
    }
    for (let i = 0; i < 3; i++) {
      const expansion = limitar((desdeGolpe + i * .12) / 1.55);
      ctx.save();
      ctx.globalAlpha = (1 - expansion) * .85;
      ctx.beginPath();
      ctx.ellipse(144, 103, 15 + i * 21 + 14 * expansion, 18 + i * 4, 0, -.65, .65);
      ctx.strokeStyle = "#d2aaff";
      ctx.lineWidth = 2.3;
      ctx.stroke();
      ctx.restore();
    }
  }

  const duelos = {
    duende: dueloDuende, arena: dueloArena, octopus: dueloOctopus, venom: dueloVenom,
  };

  const puestos = lienzos.map((lienzo) => Number(lienzo.dataset.puesto)).filter((puesto) => puesto > 1);
  const primero = Math.min(...puestos);
  const ultimo = Math.max(...puestos);
  const escenas = lienzos.map((lienzo) => {
    const puesto = Number(lienzo.dataset.puesto);
    return {
      lienzo,
      ctx: lienzo.getContext("2d"),
      puesto,
      villano: lienzo.dataset.villano,
      esfuerzo: ultimo > primero ? (ultimo - puesto) / (ultimo - primero) : 0,
    };
  }).filter(({ctx}) => ctx);

  function escenario(escena, segundos) {
    const {ctx, puesto, villano, esfuerzo} = escena;
    const lider = puesto === 1;
    ctx.lineJoin = "round";
    ctx.lineCap = "round";

    const foco = ctx.createRadialGradient(160, 65, 5, 160, 87, 186);
    foco.addColorStop(0, luces[villano]);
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
      personaje(ctx, 160, 150 + elevacion, "spider", 1.36, 1);
      return;
    }

    const tiempo = segundos % 7;
    const captura = .80 + 3.15 * esfuerzo;
    const intento = limitar(tiempo / captura);
    const xHeroe = 78 + 9 * intento;
    elipse(ctx, xHeroe, 153, 31, 5, "#090e20");
    elipse(ctx, 231, 153, 36, 5, "#090e20");
    personaje(ctx, xHeroe, 149, "spider", .92, .42 + .55 * intento, .05);
    duelos[villano](ctx, tiempo, captura, esfuerzo, [xHeroe + 32, 101 - 8 * intento]);
  }

  function escenaFija(escena) {
    const momento = escena.puesto === 1 ? 0 : .80 + 3.15 * escena.esfuerzo + .48;
    escenario(escena, momento);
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

  for (const escena of escenas) {
    if (reducir.matches) escenaFija(escena);
    else escenario(escena, 0);
  }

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
      for (const escena of escenas) escenaFija(escena);
    }
    arrancar();
  });
})();
