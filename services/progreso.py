from collections import Counter
from datetime import date, timedelta

from services.reloj import FIN_RETO, INICIO_RETO, es_dia_reto, puede_recibir_evidencia

DIAS = ("Lun", "Mar", "Mié", "Jue", "Vie", "Sáb")
SPIDER = {"codigo": "spider", "nombre": "Spider-Man", "rasgo": ""}
VILLANOS = (
    {"codigo": "duende", "nombre": "Duende Verde", "rasgo": "Planeador"},
    {"codigo": "arena", "nombre": "Hombre de Arena", "rasgo": "Tormenta de arena"},
    {"codigo": "octopus", "nombre": "Doctor Octopus", "rasgo": "Cuatro brazos mecánicos"},
    {"codigo": "venom", "nombre": "Venom", "rasgo": "Simbionte"},
)
ESTADOS = {
    "validado": ("Validado", "✓"),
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
        alto = max(.86, min(1.16, escala))
        proporcion = (medida["peso"] / 72) ** .5 / escala
        ancho = max(.82, min(1.24, proporcion))

    lunes = lunes_de(hoy)
    fechas = {date.fromisoformat(dia) for dia in dias_validados}
    por_semana = Counter(lunes_de(dia) for dia in fechas if dia <= hoy and es_dia_reto(dia))
    completas = sum(total == len(DIAS) for semana, total in por_semana.items() if semana < lunes)
    validos_semana = por_semana[lunes]
    avance = completas + validos_semana / len(DIAS)
    definicion_base = .32

    return {
        "alto": round(alto, 3),
        "ancho": round(ancho, 3),
        "definicion_base": definicion_base,
        "definicion_actual": round(min(1, definicion_base + .06 * avance), 3),
        "semanas_completas": completas + int(validos_semana == len(DIAS)),
    }


def tabla_semanal(conexion, lunes, corte):
    registros = conexion.execute(
        """
        SELECT u.id, u.nombre, e.rondas, r.estado
        FROM usuarios u
        LEFT JOIN entrenos e ON e.usuario_id = u.id AND e.dia BETWEEN ? AND ?
        LEFT JOIN evidencias_registradas r ON r.entreno_id = e.id
        LEFT JOIN participantes_reporte s ON s.usuario_id = u.id
        WHERE s.usuario_id IS NOT NULL OR NOT EXISTS (SELECT 1 FROM participantes_reporte)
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
                "cumplidos": 0,
                "rondas": 0,
            }

        participante = por_usuario[usuario]
        if fila["estado"] == "validado":
            participante["cumplidos"] += 1
            participante["rondas"] += fila["rondas"]

    return clasificar_posiciones(por_usuario.values())


def clasificar_posiciones(participantes):
    posiciones = sorted(
        participantes,
        key=lambda p: (-p["rondas"], not p["cumplidos"], p["nombre"]),
    )
    anterior = None
    puesto = 0
    for numero, participante in enumerate(posiciones, start=1):
        participante["puesto"] = None
        participante["personaje"] = None
        if not participante["cumplidos"]:
            continue

        marca = participante["rondas"]
        if marca != anterior:
            puesto = numero
            anterior = marca
        participante["puesto"] = puesto
        participante["personaje"] = SPIDER if puesto == 1 else VILLANOS[(puesto - 2) % len(VILLANOS)]

    return posiciones


def progreso_entrenamiento(registros, ahora):
    hoy = ahora.date()
    instante = ahora.timestamp()
    lunes = lunes_de(hoy)
    por_dia = {date.fromisoformat(fila["dia"]): fila for fila in registros}
    dias_validos = {
        fecha: fila
        for fecha, fila in por_dia.items()
        if fila["estado"] == "validado" and fecha <= hoy and es_dia_reto(fecha)
    }

    dia_racha = min(hoy, FIN_RETO)
    if dia_racha == hoy and hoy not in dias_validos:
        dia_racha -= timedelta(days=1)
    racha = 0
    while dia_racha >= INICIO_RETO:
        if dia_racha.weekday() != 6:
            if dia_racha not in dias_validos:
                break
            racha += 1
        dia_racha -= timedelta(days=1)

    validos = dias_validos.values()

    semana = []
    dias_disponibles = 0
    for indice, nombre in enumerate(DIAS):
        fecha = lunes + timedelta(days=indice)
        fila = por_dia.get(fecha)
        if fecha not in dias_validos and es_dia_reto(fecha) and (
            fecha > hoy or puede_recibir_evidencia(fecha, ahora)
        ):
            dias_disponibles += 1

        if fecha > hoy:
            estado = "futuro"
        elif fila is None:
            estado = "libre"
        elif fecha in dias_validos:
            estado = "validado"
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
        "dias_disponibles": dias_disponibles,
        "racha": racha,
        "record": max(
            (fila["rondas"] for fila in validos if fila["rondas"] is not None),
            default=None,
        ),
        "record_normales": max((fila["normales"] for fila in validos), default=0),
        "record_cajon": max((fila["con_apoyo"] for fila in validos), default=0),
    }
