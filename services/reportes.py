from datetime import date, datetime, timedelta

from services.progreso import DIAS, clasificar_posiciones, lunes_de
from services.reloj import FIN_RETO, INICIO_RETO, ZONA_RETO, cierre_evidencia, es_dia_reto

MULTA = 20_000


def semana_de(texto, hoy):
    try:
        fecha = date.fromisoformat(texto) if texto else hoy
    except ValueError:
        fecha = hoy
    return lunes_de(max(INICIO_RETO, min(fecha, hoy, FIN_RETO)))


def pesos(monto):
    return f"${monto:,}".replace(",", ".")


def consultar_dias(conexion, fechas, ahora, usuario_id=None):
    if not fechas:
        return {}

    marcadores = ", ".join("(?)" for _ in fechas)
    registros = conexion.execute(
        f"""
        WITH dias(dia) AS (VALUES {marcadores})
        SELECT u.id, u.nombre, dias.dia, v.entreno_id AS evidencia_id,
               CASE WHEN e.fin_ejercicio = 0 AND e.rondas = 0
                         AND v.series_dominadas IS NULL
                    THEN NULL ELSE e.rondas END AS rondas,
               v.series_dominadas, v.series_flexiones, v.series_sentadillas,
               a.estado AS ajuste, a.pago_en, autor.nombre AS comprobante_por
        FROM participantes_reporte s
        JOIN usuarios u ON u.id = s.usuario_id
        CROSS JOIN dias
        LEFT JOIN entrenos e ON e.usuario_id = u.id AND e.dia = dias.dia
        LEFT JOIN evidencias_registradas v ON v.entreno_id = e.id
        LEFT JOIN ajustes_reporte a ON a.usuario_id = u.id AND a.dia = dias.dia
        LEFT JOIN comprobantes_pago c ON c.usuario_id = a.usuario_id AND c.dia = a.dia
        LEFT JOIN usuarios autor ON autor.id = c.adjuntado_por
        WHERE (? IS NULL OR u.id = ?)
        ORDER BY u.nombre, dias.dia
        """,
        (*[fecha.isoformat() for fecha in fechas], usuario_id, usuario_id),
    ).fetchall()

    por_usuario = {}
    for fila in registros:
        fecha = date.fromisoformat(fila["dia"])
        corte = cierre_evidencia(fecha)
        pago = datetime.fromtimestamp(fila["pago_en"], ZONA_RETO) if fila["pago_en"] is not None else None
        if fecha > ahora.date():
            estado, texto = "programado", "Programado"
        elif fila["evidencia_id"] is not None:
            estado = "cumplio"
            texto = "Validado" if fila["rondas"] is None else str(fila["rondas"])
        elif fila["ajuste"] == "justificado":
            estado, texto = "justificado", "Justificado"
        elif ahora < corte:
            estado, texto = "abierto", "Por registrar"
        else:
            estado, texto = "falto", "Faltó"

        rondas = fila["rondas"] if estado == "cumplio" else None
        series = None
        if rondas is not None:
            series = (rondas, rondas, rondas)
            if fila["series_dominadas"] is not None:
                series = (fila["series_dominadas"], fila["series_flexiones"], fila["series_sentadillas"])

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
            "rondas": rondas,
            "series": series,
            "pago": pago,
            "comprobante_por": fila["comprobante_por"],
            "multa": cobro,
            "saldo": saldo,
            "vence": vence,
            "vencida": saldo > 0 and ahora > vence,
        })

    return por_usuario


def saldo_usuario(conexion, usuario_id, ahora):
    ultimo_dia = min(ahora.date(), FIN_RETO)
    fechas = [
        INICIO_RETO + timedelta(days=indice)
        for indice in range((ultimo_dia - INICIO_RETO).days + 1)
    ]
    fechas = [dia for dia in fechas if es_dia_reto(dia)]
    persona = consultar_dias(conexion, fechas, ahora, usuario_id).get(usuario_id)
    if persona is None:
        return None

    pendientes = [dia for dia in persona["dias"] if dia["saldo"]]
    return {"total": sum(dia["saldo"] for dia in pendientes), "pendientes": pendientes}


def generar_reporte(conexion, lunes, ahora):
    fechas = [lunes + timedelta(days=indice) for indice in range(len(DIAS))]
    por_usuario = consultar_dias(conexion, fechas, ahora)
    for persona in por_usuario.values():
        dias = persona["dias"]
        series_registradas = [d["series"] for d in dias if d["series"] is not None]
        persona.update(
            rondas=sum(d["rondas"] or 0 for d in dias),
            series=tuple(sum(ejercicio) for ejercicio in zip(*series_registradas)) if series_registradas else None,
            cumplidos=sum(d["estado"] == "cumplio" for d in dias),
            multa=sum(d["multa"] for d in dias),
            pagado=sum(MULTA for d in dias if d["pago"] is not None),
            saldo=sum(d["saldo"] for d in dias),
        )

    participantes = clasificar_posiciones(por_usuario.values())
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
