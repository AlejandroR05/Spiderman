from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

ZONA_RETO = ZoneInfo("America/Bogota")
EJERCICIO = 20 * 60
DESCANSO = 90
INICIO_RETO = date(2026, 12, 7)
FIN_RETO = INICIO_RETO + timedelta(days=89)
AVISO_EVIDENCIA = (
    "Las evidencias se reciben el mismo día, de lunes a sábado, "
    "antes de las 11:59 p. m. en hora de Colombia."
)


def ahora_en_colombia():
    return datetime.now(ZONA_RETO)


def es_dia_reto(dia):
    return INICIO_RETO <= dia <= FIN_RETO and dia.weekday() < 6


def cierre_evidencia(dia):
    return datetime.combine(dia, time(23, 59), tzinfo=ZONA_RETO)


def puede_recibir_evidencia(dia, ahora):
    return dia == ahora.date() and es_dia_reto(dia) and ahora < cierre_evidencia(dia)


def estado_del_reloj(entreno, ahora):
    estado = dict(entreno)
    if ahora < estado["fin_ejercicio"]:
        estado["codigo"] = None
    return estado
