from datetime import date, timedelta

from flask import Blueprint, abort, flash, g, redirect, render_template, request, send_file, url_for

from core.db import bd
from services.reloj import INICIO_RETO, ahora_en_colombia, es_dia_reto
from services.reporte_pdf import crear_pdf
from services.reportes import MULTA, generar_reporte, pesos, semana_de

reportes = Blueprint("reportes", __name__)


@reportes.before_request
def solo_organizador():
    if g.usuario is None or not g.usuario["organizador"]:
        abort(403)


@reportes.get("/reportes")
def semanal():
    ahora = ahora_en_colombia()
    lunes = semana_de(request.args.get("semana"), ahora.date())
    conexion = bd()
    reporte = generar_reporte(conexion, lunes, ahora)
    if request.args.get("descargar") == "pdf":
        return send_file(
            crear_pdf(reporte),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"reto-spider-man-{lunes.isoformat()}.pdf",
        )

    usuarios = conexion.execute(
        """
        SELECT u.id, u.nombre, s.usuario_id IS NOT NULL AS incluido
        FROM usuarios u
        LEFT JOIN participantes_reporte s ON s.usuario_id = u.id
        ORDER BY u.nombre
        """
    ).fetchall()
    return render_template(
        "reportes.html",
        reporte=reporte,
        anterior=lunes - timedelta(weeks=1) if lunes > INICIO_RETO else None,
        siguiente=lunes + timedelta(weeks=1) if lunes < semana_de(None, ahora.date()) else None,
        usuarios=usuarios,
        hoy=ahora.date(),
        multa=MULTA,
        pesos=pesos,
    )


@reportes.post("/reportes/participantes")
def guardar_participantes():
    conexion = bd()
    elegidos = set(request.form.getlist("participante"))
    validos = {str(fila["id"]) for fila in conexion.execute("SELECT id FROM usuarios").fetchall()}
    if not elegidos <= validos:
        abort(400)

    with conexion:
        conexion.execute("DELETE FROM participantes_reporte")
        for usuario_id in elegidos:
            conexion.execute(
                "INSERT INTO participantes_reporte(usuario_id) VALUES (?)",
                (int(usuario_id),),
            )

    flash("Lista de participantes guardada.")
    lunes = semana_de(request.form.get("semana"), ahora_en_colombia().date())
    return redirect(url_for("reportes.semanal", semana=lunes.isoformat()))


@reportes.post("/reportes/<int:usuario_id>/<fecha>")
def guardar_dia(usuario_id, fecha):
    ahora = ahora_en_colombia()
    try:
        dia = date.fromisoformat(fecha)
    except ValueError:
        abort(404)
    if not es_dia_reto(dia) or dia > ahora.date():
        abort(404)

    lunes = semana_de(fecha, ahora.date())
    accion = request.form.get("accion")
    conexion = bd()
    with conexion:
        conexion.execute("BEGIN IMMEDIATE")
        reporte = generar_reporte(conexion, lunes, ahora)
        persona = next((p for p in reporte["participantes"] if p["id"] == usuario_id), None)
        if persona is None:
            abort(404)
        registro = persona["dias"][dia.weekday()]

        if accion in ("justificar", "quitar_justificacion"):
            if accion == "justificar" and registro["estado"] not in ("falto", "abierto"):
                abort(409)
            if accion == "quitar_justificacion" and registro["estado"] != "justificado":
                abort(409)
            conexion.execute(
                """
                INSERT INTO ajustes_reporte(usuario_id, dia, estado) VALUES (?, ?, ?)
                ON CONFLICT(usuario_id, dia) DO UPDATE SET estado = excluded.estado
                """,
                (usuario_id, dia.isoformat(), "justificado" if accion == "justificar" else None),
            )
        elif accion in ("registrar_pago", "quitar_pago"):
            if accion == "registrar_pago" and not registro["saldo"]:
                abort(409)
            if accion == "quitar_pago" and registro["pago"] is None:
                abort(409)
            conexion.execute(
                """
                INSERT INTO ajustes_reporte(usuario_id, dia, pago_en) VALUES (?, ?, ?)
                ON CONFLICT(usuario_id, dia) DO UPDATE SET pago_en = excluded.pago_en
                """,
                (usuario_id, dia.isoformat(), ahora.timestamp() if accion == "registrar_pago" else None),
            )
        else:
            abort(400)

    flash("Reporte actualizado.")
    return redirect(url_for("reportes.semanal", semana=lunes.isoformat()))
