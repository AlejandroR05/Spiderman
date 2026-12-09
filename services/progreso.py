from collections import Counter
from datetime import date, timedelta

DIAS = ("Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom")
ESTADOS = {
    "validado": ("Validado", "✓"),
    "pendiente": ("En revisión", "…"),
    "falta": ("Falta evidencia", "!"),
    "activo": ("En curso", "↻"),
    "libre": ("Sin registro", "—"),
    "futuro": ("Próximo", "·"),
}


def lunes_de(fecha):
    return fecha - timedelta(days=fecha.weekday())


def evolucion_avatar(medida, dias_validados, hoy):
    alto = 1
    ancho = 1
    if medida and medida["peso"] > 0 and medida["estatura"] > 0:
        escala = medida["estatura"] / 170
        alto = max(.82, min(1.18, escala))
        proporcion = (medida["peso"] / 72) ** .5 / escala
        ancho = max(.74, min(1.40, proporcion))

    lunes = lunes_de(hoy)
    por_semana = Counter(
        lunes_de(date.fromisoformat(dia))
        for dia in set(dias_validados)
        if dia <= hoy.isoformat()
    )
    completas = sum(total == 7 for semana, total in por_semana.items() if semana < lunes)
    hoy_semana = por_semana[lunes]

    cambio_inicio = min(.20, .08 * completas)
    cambio_actual = min(.20, .08 * (completas + hoy_semana / 7))
    return {
        "alto": round(alto, 3),
        "ancho_inicio": round(ancho * (1 - cambio_inicio), 3),
        "ancho_actual": round(ancho * (1 - cambio_actual), 3),
    }


def tabla_semanal(conexion, lunes, corte):
    registros = conexion.execute(
        """
        SELECT u.id, u.nombre, e.rondas, r.estado
        FROM usuarios u
        LEFT JOIN entrenos e ON e.usuario_id = u.id AND e.dia BETWEEN ? AND ?
        LEFT JOIN estado_evidencias r ON r.entreno_id = e.id
        """,
        (lunes.isoformat(), corte.isoformat()),
    ).fetchall()

    por_usuario = {}
    for fila in registros:
        usuario = fila["id"]
        if usuario not in por_usuario:
            por_usuario[usuario] = {
                "id": usuario,
                "nombre": fila["nombre"],
                "puntos": 0,
                "rondas": 0,
                "pendientes": 0,
            }

        participante = por_usuario[usuario]
        if fila["estado"] == "validado":
            participante["puntos"] += 1
            participante["rondas"] += fila["rondas"]
        elif fila["estado"] == "pendiente":
            participante["pendientes"] += 1

    posiciones = sorted(
        por_usuario.values(),
        key=lambda p: (-p["puntos"], -p["rondas"], p["nombre"]),
    )
    anterior = None
    puesto = 0
    for numero, participante in enumerate(posiciones, start=1):
        marca = (participante["puntos"], participante["rondas"])
        if marca != anterior:
            puesto = numero
            anterior = marca
        participante["puesto"] = puesto if participante["puntos"] else None

    return posiciones


def progreso_entrenamiento(registros, ahora):
    hoy = ahora.date()
    instante = ahora.timestamp()
    lunes = lunes_de(hoy)
    por_dia = {fila["dia"]: fila for fila in registros}
    validos = [
        fila for fila in registros
        if fila["estado"] == "validado" and fila["dia"] <= hoy.isoformat()
    ]
    dias_validos = {fila["dia"] for fila in validos}

    dia_racha = hoy if hoy.isoformat() in dias_validos else hoy - timedelta(days=1)
    racha = 0
    while dia_racha.isoformat() in dias_validos:
        racha += 1
        dia_racha -= timedelta(days=1)

    semana = []
    for indice, nombre in enumerate(DIAS):
        fecha = lunes + timedelta(days=indice)
        fila = por_dia.get(fecha.isoformat())
        if fecha > hoy:
            estado = "futuro"
        elif fila is None:
            estado = "libre"
        elif fila["estado"] in ("validado", "pendiente"):
            estado = fila["estado"]
        elif fila["fin_ejercicio"] > instante:
            estado = "activo"
        else:
            estado = "falta"

        descripcion, simbolo = ESTADOS[estado]
        semana.append({
            "fecha": fecha, "nombre": nombre, "estado": estado,
            "descripcion": descripcion, "simbolo": simbolo,
        })

    return {
        "semana": semana,
        "dias_semana": sum(dia["estado"] == "validado" for dia in semana),
        "racha": racha,
        "record": max((fila["rondas"] for fila in validos), default=None),
        "record_normales": max((fila["normales"] for fila in validos), default=0),
        "record_cajon": max((fila["con_apoyo"] for fila in validos), default=0),
    }
