from datetime import date, datetime, timedelta

from services.progreso import DIAS, lunes_de
from services.reloj import FIN_RETO, INICIO_RETO, ZONA_RETO, cierre_evidencia

MULTA = 20_000


def semana_de(texto, hoy):
    try:
        fecha = date.fromisoformat(texto) if texto else hoy
    except ValueError:
        fecha = hoy
    return lunes_de(max(INICIO_RETO, min(fecha, hoy, FIN_RETO)))


def pesos(monto):
    return f"${monto:,}".replace(",", ".")


def generar_reporte(conexion, lunes, ahora):
    fechas = [lunes + timedelta(days=indice) for indice in range(len(DIAS))]
    registros = conexion.execute(
        """
        WITH dias(dia) AS (VALUES (?), (?), (?), (?), (?), (?))
        SELECT u.id, u.nombre, dias.dia, v.entreno_id AS evidencia_id,
               CASE WHEN e.fin_ejercicio = 0 AND e.rondas = 0
                         AND v.series_dominadas IS NULL
                    THEN NULL ELSE e.rondas END AS rondas,
               a.estado AS ajuste, a.pago_en, autor.nombre AS comprobante_por
        FROM participantes_reporte s
        JOIN usuarios u ON u.id = s.usuario_id
        CROSS JOIN dias
        LEFT JOIN entrenos e ON e.usuario_id = u.id AND e.dia = dias.dia
        LEFT JOIN evidencias_registradas v ON v.entreno_id = e.id
        LEFT JOIN ajustes_reporte a ON a.usuario_id = u.id AND a.dia = dias.dia
        LEFT JOIN comprobantes_pago c ON c.usuario_id = a.usuario_id AND c.dia = a.dia
        LEFT JOIN usuarios autor ON autor.id = c.adjuntado_por
        ORDER BY u.nombre, dias.dia
        """,
        tuple(fecha.isoformat() for fecha in fechas),
    ).fetchall()

    por_usuario = {}
    for fila in registros:
        fecha = date.fromisoformat(fila["dia"])
        corte = cierre_evidencia(fecha)
        pago = datetime.fromtimestamp(fila["pago_en"], ZONA_RETO) if fila["pago_en"] is not None else None
        if fila["evidencia_id"] is not None:
            estado = "cumplio"
            texto = "Validado" if fila["rondas"] is None else str(fila["rondas"])
        elif fila["ajuste"] == "justificado":
            estado, texto = "justificado", "Justificado"
        elif fecha > ahora.date():
            estado, texto = "programado", "Programado"
        elif ahora < corte:
            estado, texto = "abierto", "Por registrar"
        else:
            estado, texto = "falto", "Faltó"

        cobro = MULTA if estado == "falto" else 0
        vence = corte + timedelta(hours=48)
        saldo = cobro if pago is None else 0
        persona = por_usuario.setdefault(
            fila["id"], {"id": fila["id"], "nombre": fila["nombre"], "dias": []}
        )
        persona["dias"].append({
            "fecha": fecha,
            "estado": estado,
            "texto": texto,
            "evidencia_id": fila["evidencia_id"],
            "rondas": fila["rondas"] if estado == "cumplio" else None,
            "pago": pago,
            "comprobante_por": fila["comprobante_por"],
            "multa": cobro,
            "saldo": saldo,
            "vence": vence,
            "vencida": saldo > 0 and ahora > vence,
        })

    for persona in por_usuario.values():
        dias = persona["dias"]
        persona.update(
            rondas=sum(d["rondas"] or 0 for d in dias),
            cumplidos=sum(d["estado"] == "cumplio" for d in dias),
            multa=sum(d["multa"] for d in dias),
            pagado=sum(MULTA for d in dias if d["pago"] is not None),
            saldo=sum(d["saldo"] for d in dias),
        )

    participantes = sorted(por_usuario.values(), key=lambda p: (-p["rondas"], p["nombre"]))
    return {
        "lunes": lunes,
        "sabado": fechas[-1],
        "dias": list(zip(DIAS, fechas)),
        "participantes": participantes,
        "totales": {
            clave: sum(p[clave] for p in participantes)
            for clave in ("rondas", "multa", "pagado", "saldo")
        },
    }
