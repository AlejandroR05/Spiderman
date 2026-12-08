const guiasFotos = document.querySelector("#guias-ejercicios");
const selectorGuias = document.querySelector("#tipo-dominadas");
const fotosNormales = document.querySelector("#fotos-dominadas-normales");
const fotosAsistidas = document.querySelector("#fotos-dominadas-asistidas");
const gifCajon = document.querySelector("#gif-dominadas-cajon");
const tituloGuia = document.querySelector("#titulo-guia-dominadas");
const textoGuia = document.querySelector("#texto-guia-dominadas");
const controlGuias = document.querySelector("#control-guias");
const imagenInicial = gifCajon.getAttribute("src");

let reproducirGuias = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function actualizarGifCajon() {
  const animar = reproducirGuias && !document.hidden &&
    !guiasFotos.hidden && selectorGuias.value === "apoyo";
  const fuente = animar ? gifCajon.dataset.animado : imagenInicial;

  if (gifCajon.getAttribute("src") !== fuente) gifCajon.src = fuente;
}

function mostrarVariante() {
  const asistidas = selectorGuias.value === "apoyo";
  fotosNormales.hidden = asistidas;
  fotosAsistidas.hidden = !asistidas;
  tituloGuia.textContent = asistidas ? "Dominadas asistidas con cajón" : "Dominadas normales";
  textoGuia.textContent = asistidas
    ? "Apoya ambos talones en un cajón frente a la barra baja. Sube y baja con control."
    : "Sube la barbilla por encima de la barra y baja con control.";
  actualizarGifCajon();
}

function actualizarReproduccion() {
  guiasFotos.classList.toggle("reproduciendo", reproducirGuias && !document.hidden);
  controlGuias.textContent = reproducirGuias ? "Pausar guías" : "Reproducir guías";
  actualizarGifCajon();
}

selectorGuias.addEventListener("change", mostrarVariante);
controlGuias.addEventListener("click", () => {
  reproducirGuias = !reproducirGuias;
  actualizarReproduccion();
});
document.addEventListener("visibilitychange", actualizarReproduccion);

new MutationObserver(actualizarGifCajon).observe(guiasFotos, {
  attributes: true,
  attributeFilter: ["hidden"],
});

mostrarVariante();
actualizarReproduccion();