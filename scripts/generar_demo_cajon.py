from math import cos, hypot, pi, sqrt
from pathlib import Path

from PIL import Image, ImageDraw

ANCHO, ALTO = 480, 360
DESTINO = Path(__file__).resolve().parents[1] / "static" / "img" / "ejercicios"


def articulacion(origen, extremo, tramo_a, tramo_b, lado):
    dx = extremo[0] - origen[0]
    dy = extremo[1] - origen[1]
    distancia = hypot(dx, dy)
    sobre_linea = (tramo_a ** 2 - tramo_b ** 2 + distancia ** 2) / (2 * distancia)
    separacion = lado * sqrt(max(0, tramo_a ** 2 - sobre_linea ** 2))
    return (
        origen[0] + (dx * sobre_linea - dy * separacion) / distancia,
        origen[1] + (dy * sobre_linea + dx * separacion) / distancia,
    )


def trazo(dibujo, puntos, color, grosor):
    dibujo.line(puntos, fill=color, width=grosor, joint="curve")
    radio = grosor / 2
    for x, y in puntos:
        dibujo.ellipse((x - radio, y - radio, x + radio, y + radio), fill=color)


def camiseta(dibujo, hombro, cadera):
    dx = cadera[0] - hombro[0]
    dy = cadera[1] - hombro[1]
    largo = hypot(dx, dy)
    normal_x, normal_y = dy / largo, -dx / largo
    puntos = [
        (x + normal_x * lado, y + normal_y * lado)
        for (x, y), lado in (
            (hombro, 17), (cadera, 13), (cadera, -13), (hombro, -17)
        )
    ]
    dibujo.polygon(puntos, fill="#a22e48")
    trazo(dibujo, (hombro, cadera), "#a22e48", 23)


def fotograma(avance):
    imagen = Image.new("RGB", (ANCHO, ALTO), "#10182b")
    dibujo = ImageDraw.Draw(imagen)

    dibujo.line((54, 318, 426, 318), fill="#3c4c6c", width=3)
    dibujo.rounded_rectangle((76, 239, 152, 317), radius=5, fill="#795733")
    dibujo.rounded_rectangle((71, 235, 157, 243), radius=3, fill="#d6a66c")
    dibujo.rounded_rectangle((96, 257, 132, 264), radius=4, fill="#4a382a")
    trazo(dibujo, ((228, 75), (228, 314)), "#2f3c55", 9)
    trazo(dibujo, ((376, 75), (376, 314)), "#40516e", 9)
    trazo(dibujo, ((216, 100), (389, 100)), "#aebbd0", 6)

    hombro = (320 - 6 * avance, 184 - 77 * avance)
    cadera = (264 + 9 * avance, 267 - 48 * avance)
    mano = (288, 101)
    codo = articulacion(hombro, mano, 46, 44, -1)

    hombro_lejano = (hombro[0] + 29, hombro[1] - 6)
    mano_lejana = (352, 100)
    codo_lejano = articulacion(hombro_lejano, mano_lejana, 40, 39, 1)
    trazo(dibujo, (hombro_lejano, codo_lejano, mano_lejana), "#b27d6c", 11)

    for desplazamiento, color in ((-12, "#385380"), (0, "#6485b0")):
        anca = (cadera[0] + desplazamiento, cadera[1] - desplazamiento / 2)
        tobillo = (144 + desplazamiento, 230 + desplazamiento / 8)
        rodilla = articulacion(anca, tobillo, 67, 65, 1)
        trazo(dibujo, (anca, rodilla, tobillo), color, 15)

        talon = (134 + desplazamiento, 233 + desplazamiento / 8)
        punta = (122 + desplazamiento, 222 + desplazamiento / 8)
        trazo(dibujo, (tobillo, talon, punta), "#c6d6eb", 9)

    camiseta(dibujo, hombro, cadera)
    trazo(dibujo, (hombro, codo, mano), "#f3bb9f", 13)

    x, y = hombro[0] + 9, hombro[1] - 30
    trazo(dibujo, ((x, y + 11), hombro), "#f3bb9f", 11)
    dibujo.ellipse((x - 14, y - 16, x + 14, y + 16), fill="#f3bb9f")
    dibujo.pieslice((x - 14, y - 17, x + 14, y + 13), 190, 350, fill="#2c2530")
    dibujo.polygon(((x - 13, y - 4), (x - 19, y), (x - 13, y + 5)), fill="#f3bb9f")
    dibujo.ellipse((x - 10, y - 5, x - 8, y - 3), fill="#222232")

    return imagen


def main():
    DESTINO.mkdir(parents=True, exist_ok=True)
    imagenes = [fotograma((1 - cos(2 * pi * i / 32)) / 2) for i in range(32)]

    imagenes[0].save(DESTINO / "dominadas-cajon-inicio.png")
    imagenes[0].save(
        DESTINO / "dominadas-cajon.gif",
        save_all=True,
        append_images=imagenes[1:],
        duration=100,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print("Animación y fotograma inicial guardados en", DESTINO)


if __name__ == "__main__":
    main()