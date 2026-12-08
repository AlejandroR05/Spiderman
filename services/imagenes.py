from io import BytesIO

from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

register_heif_opener()

MAX_ARCHIVO = 10 * 1024 * 1024
MAX_PIXELES = 32_000_000


def preparar_imagen(archivo):
    datos = archivo.stream.read(MAX_ARCHIVO + 1)
    if not datos or len(datos) > MAX_ARCHIVO:
        raise ValueError("Adjunta una imagen de máximo 10 MB.")

    with Image.open(BytesIO(datos), formats=("JPEG", "PNG", "WEBP", "HEIF")) as imagen:
        if imagen.width * imagen.height > MAX_PIXELES:
            raise ValueError("La imagen es demasiado grande. Usa una resolución menor.")

        foto = ImageOps.exif_transpose(imagen).convert("RGB")
        foto.thumbnail((1600, 1600))

        salida = BytesIO()
        foto.save(salida, format="JPEG", quality=85)
        return salida.getvalue()