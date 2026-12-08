(() => {
  let audio;
  let activo = false;
  let pantalla = null;
  let solicitandoPantalla = false;
  let descansoPendiente = 0;
  let ultimoAviso = 0;

  function activarSonido() {
    const Contexto = window.AudioContext || window.webkitAudioContext;
    if (!Contexto) return;

    try {
      if (!audio || audio.state === "closed") audio = new Contexto();
      if (audio.state !== "running") audio.resume().catch(() => {});
    } catch {
      // El reloj puede seguir si el navegador bloquea el audio.
    }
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
      volumen.gain.exponentialRampToValueAtTime(.18, instante + .015);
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
    actualizar(ahora, finDescanso, retoActivo) {
      if (activo !== retoActivo) {
        activo = retoActivo;
        if (activo) pedirPantalla();
        else liberarPantalla();
      }

      if (!activo || !finDescanso) {
        descansoPendiente = 0;
        return;
      }
      if (ahora < finDescanso) {
        if (finDescanso !== ultimoAviso) descansoPendiente = finDescanso;
        return;
      }
      if (descansoPendiente !== finDescanso) return;

      descansoPendiente = 0;
      ultimoAviso = finDescanso;
      if (!document.hidden && ahora - finDescanso <= 3) timbre();
    },
  };

  // El primer toque permite que Web Audio reproduzca el timbre.
  document.querySelector("#reloj")?.addEventListener("click", () => {
    activarSonido();
    pedirPantalla();
  }, { capture: true });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      liberarPantalla();
    } else {
      pedirPantalla();
      if (activo && audio && audio.state !== "running") {
        audio.resume().catch(() => {});
      }
    }
  });

  window.addEventListener("pagehide", liberarPantalla);
  window.addEventListener("pageshow", pedirPantalla);
})();