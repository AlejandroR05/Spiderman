const panel = document.querySelector("#reloj");
const tiempo = document.querySelector("#tiempo");
const fase = document.querySelector("#fase");
const restante = document.querySelector("#restante");
const rondas = document.querySelector("#rondas");
const boton = document.querySelector("#accion");
const cancelarEntreno = document.querySelector("#cancelar-entreno");
const guiasDuranteReto = document.querySelector("#guias-ejercicios");
const tipoDominadas = document.querySelector("#tipo-dominadas");
const resumenDominadas = document.querySelector("#resumen-dominadas");
const errorReloj = document.querySelector("#error-reloj");
const evidencia = document.querySelector("#evidencia");
const codigo = document.querySelector("#codigo");
const csrf = document.querySelector('meta[name="csrf-token"]').content;
const DURACION_RETO = 20 * 60;

let entreno = null;
let cargado = false;
let enviando = false;
let desfase = 0;
let siguienteConsulta = 0;

function formato(segundos) {
  const total = Math.max(0, Math.ceil(segundos));
  const minutos = String(Math.floor(total / 60)).padStart(2, "0");
  return `${minutos}:${String(total % 60).padStart(2, "0")}`;
}

async function sincronizar(accion) {
  if (enviando) return;

  enviando = true;
  boton.disabled = true;
  cancelarEntreno.disabled = true;
  tipoDominadas.disabled = true;

  try {
    const respuesta = await fetch(panel.dataset.url, accion ? {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
      body: JSON.stringify({
        accion,
        dominadas: tipoDominadas.value,
        fin_ejercicio: entreno?.fin_ejercicio,
      }),
    } : { cache: "no-store" });

    const datos = await respuesta.json();
    if (!respuesta.ok) throw new Error(datos.error || "No se pudo cargar el reloj.");

    desfase = datos.ahora - Date.now() / 1000;
    entreno = datos.entreno;
    cargado = true;
    errorReloj.textContent = "";
    if (accion === "iniciar" && entreno?.fin_ejercicio > datos.ahora) {
      window.avisosReto?.inicio(entreno.fin_ejercicio);
    }
  } catch (error) {
    errorReloj.textContent = error.message;
  } finally {
    enviando = false;
    siguienteConsulta = Date.now() + 2500;
    pintar();
  }
}

function pintar() {
  tipoDominadas.disabled = enviando;

  if (!cargado) {
    boton.textContent = enviando ? "Cargando…" : "Reintentar";
    boton.disabled = enviando;
    return;
  }

  const ahora = Date.now() / 1000 + desfase;
  const descansando = Boolean(entreno && ahora < entreno.fin_descanso);
  const terminado = Boolean(entreno && ahora >= entreno.fin_ejercicio);
  const retoActivo = Boolean(entreno && !terminado);
  window.avisosReto?.actualizar(
    ahora,
    entreno?.fin_descanso ?? 0,
    retoActivo,
    entreno?.fin_ejercicio ?? 0,
  );

  cancelarEntreno.hidden = !retoActivo;
  cancelarEntreno.disabled = enviando;

  const guiasOcultas = !retoActivo;
  if (guiasDuranteReto.hidden !== guiasOcultas) {
    guiasDuranteReto.hidden = guiasOcultas;
  }

  const textoFase = terminado ? "Ejercicio completo"
    : descansando ? "Descanso" : entreno ? "Ejercicio" : "Listo para empezar";
  if (fase.textContent !== textoFase) fase.textContent = textoFase;

  const ejercicio = entreno
    ? entreno.fin_ejercicio - Math.max(ahora, entreno.fin_descanso)
    : DURACION_RETO;

  const progresoSpider = entreno?.fin_ejercicio > 0
    ? 1 - ejercicio / DURACION_RETO
    : 0;

  const inicioRonda = entreno?.fin_descanso || (entreno?.fin_ejercicio - DURACION_RETO);
  const faseSpider = descansando ? "descanso"
    : retoActivo ? "ejercicio"
    : progresoSpider >= 1 ? "fin" : "listo";

  window.dibujarSpiderReto?.({
    avance: progresoSpider,
    fase: faseSpider,
    segundosRonda: faseSpider === "ejercicio" ? Math.max(0, ahora - inicioRonda) : 0,
    asistida: tipoDominadas.value === "apoyo",
  });

  tiempo.textContent = formato(descansando ? entreno.fin_descanso - ahora : ejercicio);
  restante.hidden = !descansando;
  restante.textContent = `Ejercicio restante · ${formato(ejercicio)}`;
  rondas.textContent = entreno?.rondas ?? 0;

  resumenDominadas.hidden = !entreno?.rondas;
  if (entreno?.rondas) {
    const sinDetalle = entreno.sin_detalle ? ` · ${entreno.sin_detalle} sin detalle` : "";
    resumenDominadas.textContent =
      `Rondas por tipo: ${entreno.normales} normales · ${entreno.con_apoyo} con apoyo${sinDetalle}`;
  }

  boton.textContent = entreno ? "Completar ronda y descansar" : "Iniciar reto";
  boton.hidden = terminado;
  boton.disabled = enviando || descansando;

  evidencia.hidden = !terminado || !entreno.codigo || Boolean(entreno.estado);
  codigo.textContent = entreno?.codigo ?? "";

  if (terminado && !entreno.codigo && !entreno.estado &&
      !enviando && Date.now() >= siguienteConsulta) {
    sincronizar();
  }
}

boton.addEventListener("click", () => {
  if (!cargado) {
    sincronizar();
    return;
  }

  if (entreno && !tipoDominadas.value) {
    errorReloj.textContent = "Selecciona cómo hiciste las dominadas.";
    tipoDominadas.focus();
    return;
  }

  sincronizar(entreno ? "descansar" : "iniciar");
});

cancelarEntreno.addEventListener("click", () => {
  if (!enviando && window.confirm(
    "¿Cancelar este entrenamiento? Se borrarán las rondas de este intento."
  )) {
    sincronizar("cancelar");
  }
});

document.addEventListener("visibilitychange", () => {
  if (!document.hidden) sincronizar();
});

setInterval(pintar, 250);
sincronizar();