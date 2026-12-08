(() => {
  const archivos = {
    inicio: "inicio.mp3",
    descanso: "cuenta-regresiva.mp3",
    final: "final.mp3",
  };
  const sonando = new Set();
  const pistas = {};
  let carga;
  let audio;
  let activo = false;
  let pantalla = null;
  let solicitandoPantalla = false;
  let descansoPendiente = 0;
  let ultimoAviso = 0;
  let cuentaProgramada = 0;
  let finEntrenamiento = 0;

  const descargas = Object.entries(archivos).map(([nombre, archivo]) => [
    nombre,
    fetch(`/static/audio/${archivo}`)
      .then((respuesta) => respuesta.ok ? respuesta.arrayBuffer() : null)
      .catch(() => null),
  ]);

  function activarSonido() {
    const Contexto = window.AudioContext || window.webkitAudioContext;
    if (!Contexto) return;

    try {
      if (!audio || audio.state === "closed") audio = new Contexto();
      if (audio.state !== "running") audio.resume().catch(() => {});
      if (!carga) {
        carga = Promise.all(descargas.map(async ([nombre, descarga]) => {
          try {
            const datos = await descarga;
            if (datos) pistas[nombre] = await audio.decodeAudioData(datos);
          } catch {
            // Si falta un archivo, el reloj puede seguir usando el timbre.
          }
        }));
      }
    } catch {
      // El reloj puede seguir si el navegador bloquea el audio.
    }
  }

  function reproducir(pista, espera = 0, desde = 0) {
    if (!pista || document.hidden || audio?.state !== "running") return false;

    const fuente = audio.createBufferSource();
    fuente.buffer = pista;
    fuente.connect(audio.destination);
    fuente.onended = () => {
      sonando.delete(fuente);
      fuente.disconnect();
    };
    fuente.start(audio.currentTime + espera, desde);
    sonando.add(fuente);
    return true;
  }

  function detenerAudios() {
    for (const fuente of sonando) fuente.stop();
    sonando.clear();
  }

  function timbre() {
    if (audio?.state !== "running") return;

    const inicio = audio.currentTime + .02;
    for (const [indice, frecuencia] of [740, 988].entries()) {
      const nota = audio.createOscillator();
      const volumen = audio.createGain();
      const instante = inicio + indice * .19;

      nota.type = "sine";
      nota.frequency.value = frecuencia;
      volumen.gain.setValueAtTime(.001, instante);
      volumen.gain.exponentialRampToValueAtTime(.42, instante + .015);
      volumen.gain.exponentialRampToValueAtTime(.001, instante + .17);
      nota.connect(volumen);
      volumen.connect(audio.destination);
      nota.onended = () => {
        nota.disconnect();
        volumen.disconnect();
      };
      nota.start(instante);
      nota.stop(instante + .18);
    }
  }

  async function pedirPantalla() {
    if (!activo || document.hidden || !navigator.wakeLock ||
        pantalla || solicitandoPantalla) return;

    solicitandoPantalla = true;
    try {
      const nueva = await navigator.wakeLock.request("screen");
      if (nueva.released) return;
      if (!activo || document.hidden) {
        await nueva.release();
        return;
      }

      pantalla = nueva;
      nueva.addEventListener("release", () => {
        if (pantalla === nueva) pantalla = null;
      }, { once: true });
    } catch {
      // El sistema puede rechazar la solicitud si está ahorrando batería.
    } finally {
      solicitandoPantalla = false;
    }
  }

  function liberarPantalla() {
    const anterior = pantalla;
    pantalla = null;
    if (anterior && !anterior.released) anterior.release().catch(() => {});
  }

  window.avisosReto = {
    async inicio(finEsperado) {
      const llamada = performance.now();
      await carga;
      if (activo && finEsperado === finEntrenamiento && performance.now() - llamada < 3000) {
        reproducir(pistas.inicio);
      }
    },

    actualizar(ahora, finDescanso, retoActivo, finEjercicio) {
      finEntrenamiento = finEjercicio;
      if (activo !== retoActivo) {
        activo = retoActivo;
        if (activo) {
          pedirPantalla();
        } else {
          detenerAudios();
          liberarPantalla();
          if (finEjercicio > 0 && ahora >= finEjercicio && ahora - finEjercicio <= 3 && !document.hidden) {
            if (!reproducir(pistas.final)) timbre();
          }
        }
      }

      if (!activo || !finDescanso) {
        descansoPendiente = 0;
        return;
      }

      if (ahora < finDescanso) {
        if (finDescanso === ultimoAviso) return;
        descansoPendiente = finDescanso;

        const pista = pistas.descanso;
        const faltan = finDescanso - ahora;
        if (pista && cuentaProgramada !== finDescanso && faltan > .5 && faltan <= pista.duration + 1) {
          const margen = faltan - pista.duration;
          if (reproducir(pista, Math.max(0, margen), Math.max(0, -margen))) {
            cuentaProgramada = finDescanso;
          }
        }
        return;
      }

      if (descansoPendiente !== finDescanso) return;

      descansoPendiente = 0;
      ultimoAviso = finDescanso;
      detenerAudios();
      if (!document.hidden && ahora - finDescanso <= 3) timbre();
    },
  };

  document.querySelector("#reloj")?.addEventListener("click", () => {
    activarSonido();
    pedirPantalla();
  }, { capture: true });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      detenerAudios();
      liberarPantalla();
    } else {
      pedirPantalla();
      if (activo && audio && audio.state !== "running") {
        audio.resume().catch(() => {});
      }
    }
  });

  window.addEventListener("pagehide", () => {
    detenerAudios();
    liberarPantalla();
  });
  window.addEventListener("pageshow", pedirPantalla);
})();