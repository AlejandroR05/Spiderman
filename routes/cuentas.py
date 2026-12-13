import re

from flask import (
    Blueprint, flash, g, redirect, render_template,
    request, session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from core.db import ERRORES_INTEGRIDAD, bd
from services.progreso import evolucion_avatar, progreso_entrenamiento
from services.reloj import ahora_en_colombia, puede_recibir_evidencia

cuentas = Blueprint("cuentas", __name__)


def leer_medidas():
    try:
        peso = float(request.form.get("peso", "").replace(",", "."))
        estatura = float(request.form.get("estatura", "").replace(",", "."))
    except ValueError:
        raise ValueError("Escribe el peso en kg y la estatura en cm.") from None

    if not (0 < peso <= 500 and 0 < estatura <= 300):
        raise ValueError("Revisa el peso en kg y la estatura en cm.")
    return peso, estatura


@cuentas.route("/acceso", methods=["GET", "POST"])
def acceso():
    if g.usuario is not None:
        return redirect(url_for("reto.inicio"))

    registro = request.args.get("registro") == "1"
    if request.method == "GET":
        return render_template("acceso.html", registro=registro)

    nombre = request.form.get("nombre", "").strip().lower()
    clave = request.form.get("clave", "")
    conexion = bd()

    if registro:
        try:
            if not re.fullmatch(r"[a-z0-9_]{3,24}", nombre):
                raise ValueError("Usa entre 3 y 24 letras, números o guiones bajos.")
            if not 8 <= len(clave) <= 128:
                raise ValueError("La contraseña debe tener de 8 a 128 caracteres.")

            peso, estatura = leer_medidas()
            mes = ahora_en_colombia().strftime("%Y-%m")
            with conexion:
                usuario_id = conexion.execute(
                    "INSERT INTO usuarios(nombre, clave) VALUES (?, ?)",
                    (nombre, generate_password_hash(clave, method="pbkdf2:sha256")),
                ).lastrowid
                conexion.execute(
                    "INSERT INTO medidas VALUES (?, ?, ?, ?)",
                    (usuario_id, mes, peso, estatura),
                )
        except ValueError as error:
            flash(str(error))
            return render_template("acceso.html", registro=True), 400
        except ERRORES_INTEGRIDAD:
            flash("Ese usuario ya existe.")
            return render_template("acceso.html", registro=True), 409
    else:
        usuario = conexion.execute(
            "SELECT id, clave FROM usuarios WHERE nombre = ?", (nombre,)
        ).fetchone()
        if not usuario or len(clave) > 128 or not check_password_hash(usuario["clave"], clave):
            flash("Revisa tu usuario y contraseña.")
            return render_template("acceso.html", registro=False), 401
        usuario_id = usuario["id"]

    session.clear()
    session["usuario_id"] = usuario_id
    return redirect(url_for("reto.inicio"))


@cuentas.post("/salir")
def salir():
    session.clear()
    return redirect(url_for("cuentas.acceso"))


@cuentas.route("/progreso", methods=["GET", "POST"])
def progreso():
    conexion = bd()
    ahora = ahora_en_colombia()
    mes = ahora.strftime("%Y-%m")
    usuario_id = g.usuario["id"]

    if request.method == "POST":
        try:
            peso, estatura = leer_medidas()
            with conexion:
                conexion.execute(
                    """
                    INSERT INTO medidas VALUES (?, ?, ?, ?)
                    ON CONFLICT(usuario_id, mes) DO UPDATE
                    SET peso = excluded.peso, estatura = excluded.estatura
                    """,
                    (usuario_id, mes, peso, estatura),
                )
            flash("Medidas guardadas.")
        except ValueError as error:
            flash(str(error))
        return redirect(url_for("cuentas.progreso"))

    historial = conexion.execute(
        "SELECT mes, peso, estatura FROM medidas WHERE usuario_id = ? ORDER BY mes DESC",
        (usuario_id,),
    ).fetchall()
    actual = historial[0] if historial and historial[0]["mes"] == mes else None
    registros = conexion.execute(
        """
        SELECT e.id, e.dia, e.fin_ejercicio, r.estado,
               CASE WHEN e.fin_ejercicio = 0 AND e.rondas = 0
                         AND r.series_dominadas IS NULL
                    THEN NULL ELSE e.rondas END AS rondas,
               r.series_dominadas, r.series_flexiones, r.series_sentadillas,
               d.normales, d.con_apoyo, d.sin_detalle
        FROM entrenos e
        JOIN resumen_dominadas d ON d.entreno_id = e.id
        LEFT JOIN evidencias_registradas r ON r.entreno_id = e.id
        WHERE e.usuario_id = ? AND e.dia <= ?
        ORDER BY e.dia DESC
        """,
        (usuario_id, ahora.date().isoformat()),
    ).fetchall()

    validados = (fila["dia"] for fila in registros if fila["estado"] == "validado")
    avatar = evolucion_avatar(historial[0] if historial else None, validados, ahora.date())

    return render_template(
        "progreso.html",
        historial=historial,
        actual=actual,
        mes=mes,
        entrenos=registros,
        instante=ahora.timestamp(),
        dia_abierto=ahora.date().isoformat() if puede_recibir_evidencia(ahora.date(), ahora) else None,
        progreso=progreso_entrenamiento(registros, ahora),
        avatar=avatar,
    )
