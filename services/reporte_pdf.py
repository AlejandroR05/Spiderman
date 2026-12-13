from io import BytesIO
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from services.reportes import pesos

ANCHO, ALTO = landscape(A4)
MARGEN = 28
CONTENIDO = ANCHO - 2 * MARGEN
RETRATOS = Path(__file__).resolve().parents[1] / "static" / "img" / "podio"
CLARO = "#F4F7FF"
SUAVE = "#B4C3DE"
ROSA = "#FF86A2"
ACENTOS = {
    "spider": "#FF86A2",
    "duende": "#91E5AA",
    "arena": "#FFC48D",
    "octopus": "#99DBEB",
    "venom": "#D1B1F9",
}
COLORES_DIA = {
    "cumplio": "#72E0B0",
    "falto": "#A44A68",
    "justificado": "#7595CA",
}


def panel(canvas, x, y, ancho, alto, fondo, borde, radio=10):
    canvas.setFillColor(HexColor(fondo))
    canvas.setStrokeColor(HexColor(borde))
    canvas.setLineWidth(.8)
    canvas.roundRect(x, y, ancho, alto, radio, fill=1, stroke=1)


def texto(canvas, contenido, x, y, tamano, *, color=CLARO, negrita=False, maximo=None):
    fuente = "Helvetica-Bold" if negrita else "Helvetica"
    if maximo is not None:
        longitud = canvas.stringWidth(contenido, fuente, tamano)
        if longitud > maximo:
            tamano = max(7, tamano * maximo / longitud)
            if canvas.stringWidth(contenido, fuente, tamano) > maximo:
                while canvas.stringWidth(contenido + "…", fuente, tamano) > maximo:
                    contenido = contenido[:-1]
                contenido += "…"
    canvas.setFont(fuente, tamano)
    canvas.setFillColor(HexColor(color))
    canvas.drawString(x, y, contenido)


def encabezado(canvas, reporte):
    canvas.setFillColor(HexColor("#0D1426"))
    canvas.rect(0, 0, ANCHO, ALTO, fill=1, stroke=0)

    y = ALTO - 82
    panel(canvas, MARGEN, y, CONTENIDO, 56, "#192743", "#395072", 12)
    canvas.saveState()
    recorte = canvas.beginPath()
    recorte.roundRect(MARGEN, y, CONTENIDO, 56, 12)
    canvas.clipPath(recorte, stroke=0, fill=0)
    foco_x, foco_y = ANCHO - 129, ALTO - 22
    canvas.setStrokeColor(HexColor("#344C72"))
    canvas.setLineWidth(.7)
    for distancia in (12, 27, 46, 70, 98, 127, 158):
        canvas.arc(foco_x - distancia, foco_y - distancia,
                   foco_x + distancia, foco_y + distancia, 161, 144)
    for destino in (foco_x - 190, foco_x - 104, foco_x - 24, foco_x + 67):
        canvas.line(foco_x, foco_y, destino, y - 12)
    canvas.restoreState()

    texto(canvas, "SPIDEY TRACKER", MARGEN + 14, y + 38, 9.5, color=ROSA, negrita=True)
    texto(canvas, "Podio semanal", MARGEN + 14, y + 11, 25, negrita=True)
    semana = f"{reporte['lunes']:%d/%m/%Y} al {reporte['sabado']:%d/%m/%Y}"
    canvas.setFillColor(HexColor(CLARO))
    canvas.setFont("Helvetica-Bold", 11)
    canvas.drawRightString(ANCHO - MARGEN - 15, y + 33, semana)
    canvas.setFillColor(HexColor(SUAVE))
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(ANCHO - MARGEN - 15, y + 16, "Clasificación por rondas con evidencia · Barras de lunes a sábado")


def pie(canvas, totales, pagina):
    canvas.setStrokeColor(HexColor("#395072"))
    canvas.line(MARGEN, 36, ANCHO - MARGEN, 36)
    resumen = (
        f"Grupo  ·  {totales['rondas']} rondas  ·  Multas {pesos(totales['multa'])}"
        f"  ·  Pagado {pesos(totales['pagado'])}  ·  Por pagar {pesos(totales['saldo'])} COP"
    )
    texto(canvas, resumen, MARGEN, 22, 9, negrita=True, maximo=CONTENIDO - 144)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(HexColor(SUAVE))
    canvas.drawRightString(ANCHO - MARGEN, 22, f"Hora de Colombia  ·  Página {pagina}")


def retrato(canvas, personaje, centro, y, ancho, alto):
    imagen = ImageReader(str(RETRATOS / f"{personaje['codigo']}.png"))
    original_ancho, original_alto = imagen.getSize()
    escala = min(ancho / original_ancho, alto / original_alto)
    ancho_dibujo = original_ancho * escala
    canvas.drawImage(imagen, centro - ancho_dibujo / 2, y, width=ancho_dibujo,
                     height=original_alto * escala, mask="auto")


def barra_dias(canvas, persona, x, y, ancho):
    dias = persona["dias"]
    espacio = 3
    segmento = (ancho - espacio * (len(dias) - 1)) / len(dias)
    for indice, dia in enumerate(dias):
        canvas.setFillColor(HexColor(COLORES_DIA.get(dia["estado"], "#34425C")))
        canvas.roundRect(x + indice * (segmento + espacio), y, segmento, 4.5, 2,
                         fill=1, stroke=0)


def leyenda_dias(canvas, y):
    for etiqueta, color, margen in (
        ("Día validado", COLORES_DIA["cumplio"], 208),
        ("Falta", COLORES_DIA["falto"], 125),
        ("Justificado", COLORES_DIA["justificado"], 73),
    ):
        x = ANCHO - MARGEN - margen
        canvas.setFillColor(HexColor(color))
        canvas.roundRect(x, y + 1, 8, 5, 2, fill=1, stroke=0)
        texto(canvas, etiqueta, x + 13, y, 8, color=SUAVE)


def numeros(canvas, persona, x, y, ancho, tamano):
    rondas = persona["rondas"]
    etiqueta_rondas = "ronda" if rondas == 1 else "rondas"
    texto(canvas, f"{persona['cumplidos']}/{len(persona['dias'])} días  ·  {rondas} {etiqueta_rondas}",
          x, y, tamano, negrita=True, maximo=ancho)

    if persona["series"] is None:
        series = "Series sin detalle"
    else:
        dominadas, flexiones, sentadillas = persona["series"]
        etiqueta = "Series  ·  " if ancho >= 150 else ""
        series = f"{etiqueta}Dom. {dominadas}  Flex. {flexiones}  Sent. {sentadillas}"
    texto(canvas, series, x, y - 13, 8.5, color=SUAVE, maximo=ancho)

    pago = f"Pagó {pesos(persona['pagado'])}  ·  Debe {pesos(persona['saldo'])}"
    texto(canvas, pago, x, y - 26, 8.5, color=ROSA if persona["saldo"] else SUAVE, maximo=ancho)


def pedestal(canvas, persona, centro, base, ancho):
    puesto = persona["puesto"]
    personaje = persona["personaje"]
    color = ACENTOS[personaje["codigo"]]
    altura = {1: 116, 2: 102, 3: 90}[puesto]
    arriba = base + altura
    x = centro - ancho / 2

    fondo = {"spider": "#462039", "duende": "#204139", "arena": "#473128"}.get(personaje["codigo"], "#2B3150")
    canvas.setFillColor(HexColor(fondo))
    canvas.circle(centro, arriba + 44, 43, fill=1, stroke=0)
    canvas.setStrokeColor(HexColor(color))
    canvas.setLineWidth(.85)
    canvas.circle(centro, arriba + 44, 37, fill=0, stroke=1)
    retrato(canvas, personaje, centro, arriba - 1, 115, 95 if puesto == 1 else 88)

    panel(canvas, x, base, ancho, altura, fondo, color)
    canvas.setFillColor(HexColor(color))
    canvas.roundRect(x + 12, arriba - 27, 28, 18, 5, fill=1, stroke=0)
    texto(canvas, f"#{puesto}", x + 18, arriba - 21, 10, color="#131C2E", negrita=True)
    texto(canvas, persona["nombre"], x + 48, arriba - 21, 15, negrita=True, maximo=ancho - 61)
    texto(canvas, personaje["nombre"], x + 13, arriba - 36, 10, color=color, negrita=True)
    numeros(canvas, persona, x + 13, arriba - 51, ancho - 26, 11)
    barra_dias(canvas, persona, x + 13, base + 5, ancho - 26)


def tarjeta(canvas, persona, x, y, ancho):
    personaje = persona["personaje"]
    acento = ACENTOS[personaje["codigo"]] if personaje else SUAVE
    panel(canvas, x, y, ancho, 91, "#18253E", "#354968", 9)

    if personaje:
        retrato(canvas, personaje, x + ancho - 31, y + 17, 53, 61)
        texto(canvas, f"#{persona['puesto']}", x + 11, y + 72, 10, color=acento, negrita=True)
        nombre_x, nombre_ancho = x + 39, ancho - 93
    else:
        nombre_x, nombre_ancho = x + 11, ancho - 22

    texto(canvas, persona["nombre"], nombre_x, y + 72, 11, negrita=True, maximo=nombre_ancho)
    texto(canvas, personaje["nombre"] if personaje else "Sin puesto",
          x + 11, y + 58, 9, color=acento, negrita=True, maximo=ancho - 69)
    numeros(canvas, persona, x + 11, y + 44, ancho - 69, 9)
    barra_dias(canvas, persona, x + 11, y + 7, ancho - 22)


def cuadricula(canvas, participantes, arriba):
    espacio = 10
    ancho = (CONTENIDO - espacio * 3) / 4
    for inicio in range(0, len(participantes), 4):
        fila = participantes[inicio:inicio + 4]
        ancho_fila = len(fila) * (ancho + espacio) - espacio
        izquierda = (ANCHO - ancho_fila) / 2
        y = arriba - 91 - (inicio // 4) * 101
        for columna, persona in enumerate(fila):
            tarjeta(canvas, persona, izquierda + columna * (ancho + espacio), y, ancho)


def crear_pdf(reporte):
    salida = BytesIO()
    canvas = Canvas(salida, pagesize=(ANCHO, ALTO))
    canvas.setTitle("Podio semanal del Reto Spider-Man")
    participantes = reporte["participantes"]
    podio = [p for p in participantes if p["puesto"] is not None][:3]

    encabezado(canvas, reporte)
    if podio:
        panel(canvas, MARGEN, 275, CONTENIDO, 222, "#142038", "#304666", 13)
        canvas.setStrokeColor(HexColor("#314363"))
        canvas.line(MARGEN + 16, 281, ANCHO - MARGEN - 16, 281)
        espacios = ((ANCHO / 2, 230), (ANCHO / 2 - 240, 187), (ANCHO / 2 + 240, 187))
        for persona, (centro, ancho) in zip(podio, espacios):
            pedestal(canvas, persona, centro, 281, ancho)

        demas = participantes[len(podio):]
        if demas:
            texto(canvas, "Más posiciones", MARGEN, 250, 15, negrita=True)
            leyenda_dias(canvas, 250)
            cuadricula(canvas, demas[:8], 237)
        restantes = demas[8:]
    else:
        nota = ("La clasificación se abre con el primer entrenamiento validado."
                if participantes else "Selecciona los participantes oficiales en Reportes.")
        texto(canvas, nota, MARGEN, 477, 12, color=SUAVE)
        cuadricula(canvas, participantes[:16], 454)
        restantes = participantes[16:]

    pie(canvas, reporte["totales"], 1)
    canvas.showPage()

    for inicio in range(0, len(restantes), 16):
        encabezado(canvas, reporte)
        texto(canvas, "Más posiciones", MARGEN, 484, 15, negrita=True)
        leyenda_dias(canvas, 484)
        cuadricula(canvas, restantes[inicio:inicio + 16], 469)
        pie(canvas, reporte["totales"], 2 + inicio // 16)
        canvas.showPage()

    canvas.save()
    salida.seek(0)
    return salida

