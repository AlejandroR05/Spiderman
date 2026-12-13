const panel = document.querySelector("#reloj");
const tiempo = document.querySelector("#tiempo");
const fase = document.querySelector("#fase");
const restante = document.querySelector("#restante");
const plazoEvidencia = document.querySelector("#plazo-evidencia");
const controlesDia = document.querySelector("#controles-dia");
const subirEvidenciaDia = document.querySelector("#subir-evidencia-dia");
const verEvidenciaDia = document.querySelector("#ver-evidencia-dia");
const rondas = document.querySelector("#rondas");
const boton = document.querySelector("#accion");
const cancelarEntreno = document.querySelector("#cancelar-entreno");
const guiasDuranteReto = document.querySelector("#guias-ejercicios");
const tipoDominadas = document.querySelector("#tipo-dominadas");
const campoDominadas = document.querySelector("#campo-dominadas");
const resumenDominadas = document.querySelector("#resumen-dominadas");
const errorReloj = document.querySelector("#error-reloj");
const evidencia = document.querySelector("#evidencia");
const resumenEntreno = document.querySelector("#resumen-entreno");
const resumenRondas = document.querySelector("#resumen-rondas");
const resumenActivo = document.querySelector("#resumen-activo");
const resumenDescanso = document.querySelector("#resumen-descanso");
const estadoResumen = document.querySelector("#estado-resumen");
const codigo = document.querySelector("#codigo");
const csrf = document.querySelector('meta[name="csrf-token"]').content;
const DURACION_RETO = 20 * 60;
const DURACION_DESCANSO = Number(panel.dataset.duracionDescanso) || 90;

let entreno = null;
let cargado = false;
let enviando = false;
let desfase = 0;
let cierreEvidencia = null;
let descansoSemanal = false;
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
    if (datos.dia !== panel.dataset.dia) {
      window.location.reload();
      return;
    }

    cierreEvidencia = datos.cierre_evidencia;
    descansoSemanal = datos.descanso_semanal;
    if (datos.evidencia_url) {
      verEvidenciaDia.href = datos.evidencia_url;
    } else {
      verEvidenciaDia.removeAttribute("href");
    }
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
  const diaCumplido = entreno?.estado === "validado";
  const admiteEvidencia = cierreEvidencia !== null && ahora < cierreEvidencia;
  const relojCerrado = !entreno && !admiteEvidencia;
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

  const textoFase = diaCumplido ? "Día cumplido"
    : terminado ? (admiteEvidencia ? "Falta evidencia" : "Registro cerrado")
    : descansando ? "Descanso"
    : entreno ? "Ejercicio"
    : descansoSemanal ? "Domingo de descanso"
    : cierreEvidencia === null ? "Sin jornada de reto"
    : relojCerrado ? "Registro cerrado" : "Listo para empezar";
  if (fase.textContent !== textoFase) fase.textContent = textoFase;
  fase.classList.toggle("fase-cumplida", diaCumplido);

  plazoEvidencia.hidden = !terminado || diaCumplido || !admiteEvidencia;
  if (!plazoEvidencia.hidden) {
    const minutos = Math.ceil((cierreEvidencia - ahora) / 60);
    const horas = Math.floor(minutos / 60);
    const duracion = horas ? `${horas} h ${minutos % 60} min` : `${minutos} min`;
    const textoPlazo = `Te quedan ${duracion} para subir la foto.`;
    if (plazoEvidencia.textContent !== textoPlazo) plazoEvidencia.textContent = textoPlazo;
  }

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

  tiempo.hidden = terminado || relojCerrado;
  tiempo.textContent = formato(descansando ? entreno.fin_descanso - ahora : ejercicio);
  restante.hidden = !descansando;
  restante.textContent = `Ejercicio restante · ${formato(ejercicio)}`;
  rondas.textContent = entreno?.rondas ?? 0;
  rondas.parentElement.hidden = relojCerrado;

  campoDominadas.hidden = terminado || relojCerrado;
  resumenDominadas.hidden = !(entreno?.fin_ejercicio > 0 && entreno.rondas);
  if (!resumenDominadas.hidden) {
    const sinDetalle = entreno.sin_detalle ? ` · ${entreno.sin_detalle} sin detalle` : "";
    resumenDominadas.textContent =
      `Rondas por tipo: ${entreno.normales} normales · ${entreno.con_apoyo} con apoyo${sinDetalle}`;
  }

  boton.textContent = entreno ? "Completar ronda y descansar" : "Iniciar reto";
  boton.hidden = terminado || relojCerrado;
  boton.disabled = enviando || descansando;

  const sesionCompleta = terminado && entreno.fin_ejercicio > 0;
  resumenEntreno.hidden = !sesionCompleta;
  evidencia.hidden = !sesionCompleta || !admiteEvidencia || !entreno.codigo || diaCumplido;
  codigo.textContent = entreno?.codigo ?? "";
  subirEvidenciaDia.hidden = evidencia.hidden;
  verEvidenciaDia.hidden = !verEvidenciaDia.hasAttribute("href");
  controlesDia.hidden = boton.hidden && subirEvidenciaDia.hidden && verEvidenciaDia.hidden;
  estadoResumen.hidden = !sesionCompleta || diaCumplido || admiteEvidencia;

  if (sesionCompleta) {
    resumenRondas.textContent = entreno.rondas;
    resumenActivo.textContent = formato(DURACION_RETO);
    resumenDescanso.textContent = formato(entreno.rondas * DURACION_DESCANSO);
  }

  if (terminado && admiteEvidencia && !entreno.codigo && !entreno.estado &&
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

subirEvidenciaDia.addEventListener("click", () => {
  evidencia.focus({ preventScroll: true });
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
