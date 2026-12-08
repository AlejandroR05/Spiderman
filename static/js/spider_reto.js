(() => {
  const lienzo = document.querySelector("#spider-reto");
  const dibujo = lienzo?.getContext("2d");
  if (!dibujo) return;

  const borde = "#101323";
  let ultimo = -1;

  function forma(trazo, relleno, grosor = 3) {
    const camino = new Path2D(trazo);
    dibujo.fillStyle = relleno;
    dibujo.fill(camino);

    if (grosor) {
      dibujo.strokeStyle = borde;
      dibujo.lineWidth = grosor;
      dibujo.stroke(camino);
    }

    return camino;
  }

  function telarana(x, y, radio, color, paso) {
    dibujo.strokeStyle = color;
    dibujo.lineWidth = 1.1;
    dibujo.beginPath();

    for (let i = 0; i < 12; i++) {
      const angulo = i * Math.PI / 6;
      dibujo.moveTo(x, y);
      dibujo.lineTo(x + Math.cos(angulo) * radio, y + Math.sin(angulo) * radio);
    }

    for (let r = paso; r < radio; r += paso) {
      dibujo.moveTo(x + r, y);
      dibujo.arc(x, y, r, 0, 2 * Math.PI);
    }

    dibujo.stroke();
  }

  window.dibujarSpiderReto = (avance) => {
    const progreso = Math.round(Math.min(1, Math.max(0, avance)) * 100);
    if (progreso === ultimo) return;
    ultimo = progreso;

    const p = progreso / 100;
    const hombro = 52 - 6 * p;
    const abdomen = 70 - 34 * p;
    const cadera = 52 - 17 * p;

    const noche = dibujo.createLinearGradient(0, 300, 285, 0);
    noche.addColorStop(0, "#0b1224");
    noche.addColorStop(1, "#294680");
    dibujo.fillStyle = noche;
    dibujo.fillRect(0, 0, 300, 320);
    telarana(285, 22, 175, "#9dc0fc50", 24);
    telarana(12, 271, 105, "#9dc0fc35", 20);
    forma("M 0 281 H 32 V 251 H 56 V 265 H 78 V 306 H 0 Z", "#111a33", 0);
    forma("M 227 307 V 254 H 249 V 237 H 272 V 261 H 300 V 320 H 227 Z", "#111a33", 0);
    forma("M 0 307 H 300 V 320 H 0 Z", "#101525", 0);

    dibujo.save();
    dibujo.translate(150, 0);
    dibujo.lineJoin = "round";

    const rojo = dibujo.createLinearGradient(-60, 60, 65, 240);
    rojo.addColorStop(0, "#ff5b65");
    rojo.addColorStop(.48, "#d92242");
    rojo.addColorStop(1, "#891431");

    const azul = dibujo.createLinearGradient(-50, 120, 55, 285);
    azul.addColorStop(0, "#4d84ce");
    azul.addColorStop(1, "#1b3367");

    for (const lado of [-1, 1]) {
      dibujo.save();
      dibujo.scale(lado, 1);

      forma(`M 3 209 Q ${cadera - 4} 203 ${cadera} 222
             L ${cadera - 3} 278 Q ${cadera - 13} 289 13 280 L 3 235 Z`, azul);
      forma(`M 13 270 L ${cadera - 3} 270 L ${cadera + 7} 293
             Q ${cadera + 11} 302 ${cadera} 302 H 12 Q 7 301 9 293 Z`, rojo);

      forma(`M ${hombro - 7} 124
             Q ${hombro + 12} 117 ${hombro + 18} 139
             L ${abdomen + 15} 182 Q ${abdomen + 9} 200 ${abdomen - 3} 186
             L ${hombro - 9} 152 Z`, azul);
      forma(`M ${abdomen - 5} 178 Q ${abdomen + 8} 169 ${abdomen + 15} 182
             L ${abdomen + 17} 210 Q ${abdomen + 12} 224 ${abdomen + 2} 215
             L ${abdomen - 6} 206 Z`, rojo);

      dibujo.restore();
    }

    forma(`M -20 111 Q -${hombro} 111 -${hombro} 134
          C -${abdomen + 8} 151 -${abdomen + 10} 189 -${cadera} 211
          Q 0 233 ${cadera} 211
          C ${abdomen + 10} 189 ${abdomen + 8} 151 ${hombro} 134
          Q ${hombro} 111 20 111 Z`, azul);

    const frente = abdomen * .76;
    const traje = forma(`M -19 109 Q -${hombro - 7} 118 -${hombro - 9} 142
                        Q -${frente + 9} 171 -${frente} 198
                        Q 0 221 ${frente} 198
                        Q ${frente + 9} 171 ${hombro - 9} 142
                        Q ${hombro - 7} 118 19 109 Z`, rojo);
    dibujo.save();
    dibujo.clip(traje);
    telarana(0, 132, 103, "#40112580", 14);
    dibujo.restore();

    forma("M -4 148 Q 0 141 4 148 L 5 161 Q 0 168 -5 161 Z", "#151323", 0);
    const patas = new Path2D(
      "M 2 150 L 10 143 L 15 144 M 3 153 L 13 149 L 17 152 " +
      "M 3 156 L 13 157 L 17 163 M 3 159 L 10 164 L 12 171"
    );

    for (const lado of [-1, 1]) {
      dibujo.save();
      dibujo.scale(lado, 1);
      dibujo.lineWidth = 2;
      dibujo.strokeStyle = "#151323";
      dibujo.stroke(patas);
      dibujo.restore();
    }

    const mascara = forma(
      "M 0 29 C -48 29 -43 92 -21 109 Q 0 123 21 109 C 43 92 48 29 0 29 Z",
      rojo
    );
    dibujo.save();
    dibujo.clip(mascara);
    telarana(0, 72, 57, "#401125a6", 12);
    dibujo.restore();

    for (const lado of [-1, 1]) {
      dibujo.save();
      dibujo.scale(lado, 1);
      forma("M 7 72 Q 17 63 31 55 Q 36 77 24 91 Q 11 95 7 72 Z", "#f9f6ee", 4);
      dibujo.restore();
    }

    dibujo.restore();
  };

  window.dibujarSpiderReto(0);
})();