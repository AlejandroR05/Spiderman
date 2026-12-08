from datetime import datetime
from zoneinfo import ZoneInfo

ZONA_RETO = ZoneInfo("America/Bogota")
EJERCICIO = 20 * 60
DESCANSO = 90


def ahora_en_colombia():
    return datetime.now(ZONA_RETO)


def estado_del_reloj(entreno, ahora):
    estado = dict(entreno)
    if ahora < estado["fin_ejercicio"]:
        estado["codigo"] = None
    return estado