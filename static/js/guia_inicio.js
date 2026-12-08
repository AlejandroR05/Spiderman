(() => {
  const guia = document.querySelector("#guia-inicio");
  const abrir = document.querySelector("#abrir-guia-inicio");
  if (!guia || typeof guia.showModal !== "function") return;

  const pasos = Array.from(guia.querySelectorAll("[data-paso]"));
  const avance = guia.querySelector("#guia-avance");
  const anterior = guia.querySelector("#guia-anterior");
  const siguiente = guia.querySelector("#guia-siguiente");
  const omitir = guia.querySelector("#guia-omitir");
  const clave = `reto:guia-inicio:v1:${guia.dataset.cuenta}`;
  let indice = 0;

  function pintarPaso() {
    pasos.forEach((paso, posicion) => {
      paso.hidden = posicion !== indice;
    });
    avance.textContent = `Paso ${indice + 1} de ${pasos.length}`;
    anterior.disabled = indice === 0;
    siguiente.textContent = indice === pasos.length - 1 ? "Listo" : "Siguiente";
    guia.scrollTop = 0;
    pasos[indice].querySelector("h3").focus({ preventScroll: true });
  }

  function mostrarGuia() {
    if (guia.open) return;
    indice = 0;
    guia.showModal();
    pintarPaso();
  }

  abrir.hidden = false;
  abrir.addEventListener("click", mostrarGuia);

  anterior.addEventListener("click", () => {
    if (indice === 0) return;
    indice -= 1;
    pintarPaso();
  });

  siguiente.addEventListener("click", () => {
    if (indice === pasos.length - 1) {
      guia.close();
      return;
    }
    indice += 1;
    pintarPaso();
  });

  omitir.addEventListener("click", () => guia.close());

  guia.addEventListener("close", () => {
    try {
      localStorage.setItem(clave, "vista");
    } catch {
      // El navegador puede bloquear el almacenamiento local.
    }
  });

  let vista = false;
  try {
    vista = localStorage.getItem(clave) === "vista";
  } catch {
    // La guía puede abrirse aunque el almacenamiento esté bloqueado.
  }

  if (guia.dataset.automatica === "si" && !vista) mostrarGuia();
})();