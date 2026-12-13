from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from services.reportes import pesos

ANCHO, ALTO = landscape(A4)
MARGEN = 32
CONTENIDO = ANCHO - 2 * MARGEN
TINTA = "#171D34"
SUAVE = "#596887"
ROJO = "#A51F40"


def encabezado(canvas, semana):
    x, y = MARGEN, ALTO - 149
    canvas.setFillColor(HexColor("#F2F5FB"))
    canvas.rect(0, 0, ANCHO, ALTO, fill=1, stroke=0)

    canvas.setFillColor(HexColor("#151C34"))
    canvas.roundRect(x, y, CONTENIDO, 117, 13, fill=1, stroke=0)
    canvas.saveState()
    recorte = canvas.beginPath()
    recorte.roundRect(x, y, CONTENIDO, 117, 13)
    canvas.clipPath(recorte, stroke=0, fill=0)
    centro_x, centro_y = ANCHO - MARGEN - 43, ALTO - 45
    canvas.setStrokeColor(HexColor("#34527F"))
    canvas.setLineWidth(0.85)
    for destino_x, destino_y in (
        (centro_x - 222, centro_y - 19),
        (centro_x - 191, centro_y - 72),
        (centro_x - 134, centro_y - 104),
        (centro_x - 56, centro_y - 123),
        (centro_x + 31, centro_y - 125),
    ):
        canvas.line(centro_x, centro_y, destino_x, destino_y)
    for radio in (20, 40, 65, 95, 130, 170):
        canvas.arc(centro_x - radio, centro_y - radio, centro_x + radio, centro_y + radio, 175, 116)
    canvas.restoreState()

    canvas.setFillColor(HexColor("#FF8799"))
    canvas.setFont("Helvetica-Bold", 12)
    canvas.drawString(x + 22, y + 85, "RETO SPIDER-MAN")
    canvas.setFillColor(HexColor("#F5F6FF"))
    canvas.setFont("Helvetica-Bold", 31)
    canvas.drawString(x + 22, y + 48, "Reporte semanal")
    canvas.setFillColor(HexColor("#C4D4F5"))
    canvas.setFont("Helvetica", 11)
    canvas.drawString(x + 22, y + 24, semana)

    canvas.setStrokeColor(HexColor("#C9D4E9"))
    canvas.line(x, 36, ANCHO - x, 36)
    canvas.setFillColor(HexColor(SUAVE))
    canvas.setFont("Helvetica", 9)
    canvas.drawString(x, 23, "Hora de Colombia · Valores en COP")
    canvas.drawRightString(ANCHO - x, 23, f"Página {canvas.getPageNumber()}")


def crear_pdf(reporte):
    salida = BytesIO()
    documento = SimpleDocTemplate(
        salida, pagesize=(ANCHO, ALTO),
        leftMargin=MARGEN - 6, rightMargin=MARGEN - 6,
        topMargin=156, bottomMargin=43,
        title="Reporte semanal del Reto Spider-Man",
    )

    def celda(texto, *, fuente="Helvetica", tamano=10, color=TINTA, alineacion=TA_CENTER):
        return Paragraph(escape(str(texto)), ParagraphStyle(
            "Reporte", fontName=fuente, fontSize=tamano, leading=tamano + 3,
            textColor=HexColor(color), alignment=alineacion,
        ))

    totales = reporte["totales"]
    resumen = Table(
        [[celda(etiqueta, color=SUAVE, tamano=9, alineacion=TA_LEFT) for etiqueta in (
            "Rondas registradas", "Multas de la semana", "Pagado", "Saldo por pagar",
        )],
         [celda(valor, fuente="Helvetica-Bold", tamano=17, color=color, alineacion=TA_LEFT)
          for valor, color in (
             (totales["rondas"], TINTA),
             (pesos(totales["multa"]), TINTA),
             (pesos(totales["pagado"]), TINTA),
             (pesos(totales["saldo"]), ROJO),
          )]],
        colWidths=[CONTENIDO / 4] * 4,
    )
    resumen.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#FFFFFF")),
        ("BOX", (0, 0), (-1, -1), .7, HexColor("#CAD6EE")),
        ("LINEBEFORE", (1, 0), (-1, -1), .65, HexColor("#D6E0F1")),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (-1, 0), 9),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 9),
    ]))

    titulos = ["Participante"] + [
        f"{nombre} {fecha:%d/%m}" for nombre, fecha in reporte["dias"]
    ] + ["Rondas", "Cumplidos", "Multa", "Pagado", "Debe"]
    filas = [[
        celda(titulo, fuente="Helvetica-Bold", color="#FFFFFF", tamano=9,
              alineacion=TA_LEFT if indice == 0 else TA_CENTER)
        for indice, titulo in enumerate(titulos)
    ]]
    for persona in reporte["participantes"]:
        dias = []
        for dia in persona["dias"]:
            if dia["estado"] == "cumplio":
                color = "#146447"
            elif dia["estado"] == "falto":
                color = ROJO
            else:
                color = SUAVE
            dias.append(celda(dia["texto"], tamano=8.5, fuente="Helvetica-Bold", color=color))

        filas.append([
            celda(persona["nombre"], fuente="Helvetica-Bold", alineacion=TA_LEFT),
            *dias,
            celda(persona["rondas"], fuente="Helvetica-Bold"),
            celda(persona["cumplidos"]),
            celda(pesos(persona["multa"]), tamano=9),
            celda(pesos(persona["pagado"]), tamano=9),
            celda(pesos(persona["saldo"]), fuente="Helvetica-Bold", tamano=9,
                  color=ROJO if persona["saldo"] else TINTA),
        ])

    anchos = [126] + [62] * 6 + [52, 62, 55, 55]
    tabla = Table(filas, colWidths=[*anchos, CONTENIDO - sum(anchos)], repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#263453")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#FFFFFF"), HexColor("#E8EFFA")]),
        ("LINEBELOW", (0, 1), (-1, -1), .45, HexColor("#CCD7EB")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))

    historia = [resumen, Spacer(1, 13)]
    if reporte["participantes"]:
        historia.extend([tabla, Spacer(1, 11)])
        nota = 'Cada número indica rondas con evidencia. "Validado" indica que aún falta la cantidad de rondas.'
    else:
        nota = "Selecciona los participantes oficiales en Reportes para incluirlos en el PDF."
    historia.append(celda(nota, tamano=9, color=SUAVE, alineacion=TA_LEFT))

    semana = f"{reporte['lunes']:%d/%m/%Y} al {reporte['sabado']:%d/%m/%Y}"

    def pintar_pagina(canvas, _documento):
        encabezado(canvas, semana)

    documento.build(historia, onFirstPage=pintar_pagina, onLaterPages=pintar_pagina)
    salida.seek(0)
    return salida

