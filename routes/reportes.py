from datetime import date, timedelta

from flask import Blueprint, Response, abort, flash, g, redirect, render_template, request, send_file, url_for
from PIL import Image

from core.db import bd
from services.imagenes import preparar_imagen
from services.reloj import INICIO_RETO, ahora_en_colombia, es_dia_reto
from services.reporte_pdf import crear_pdf
from services.reportes import MULTA, generar_reporte, pesos, semana_de

reportes = Blueprint("reportes", __name__)


def puede_gestionar(conexion, *, configurar=False):
    permiso = conexion.execute(
        """
        SELECT EXISTS (SELECT 1 FROM participantes_reporte WHERE usuario_id = ?)
            OR (? AND NOT EXISTS (SELECT 1 FROM participantes_reporte)) AS permitido
        """,
        (g.usuario["id"], int(configurar)),
    ).fetchone()
    return bool(permiso["permitido"])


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

    editar_grupo = puede_gestionar(conexion, configurar=True)
    usuarios = conexion.execute(
        """
        SELECT u.id, u.nombre, s.usuario_id IS NOT NULL AS incluido
        FROM usuarios u
        LEFT JOIN participantes_reporte s ON s.usuario_id = u.id
        ORDER BY u.nombre
        """
    ).fetchall() if editar_grupo else []
    return render_template(
        "reportes.html",
        reporte=reporte,
        anterior=lunes - timedelta(weeks=1) if lunes > INICIO_RETO else None,
        siguiente=lunes + timedelta(weeks=1) if lunes < semana_de(None, ahora.date()) else None,
        gestionar=puede_gestionar(conexion),
        dia_para_pagar=request.args.get("pago"),
        editar_grupo=editar_grupo,
        usuarios=usuarios,
        multa=MULTA,
        pesos=pesos,
    )


@reportes.post("/reportes/participantes")
def guardar_participantes():
    conexion = bd()
    elegidos = set(request.form.getlist("participante"))
    lunes = semana_de(request.form.get("semana"), ahora_en_colombia().date())
    volver = url_for("reportes.semanal", semana=lunes.isoformat())

    with conexion:
        conexion.execute("BEGIN IMMEDIATE")
        if not puede_gestionar(conexion, configurar=True):
            abort(403)

        validos = {str(fila["id"]) for fila in conexion.execute("SELECT id FROM usuarios").fetchall()}
        if not elegidos <= validos:
            abort(400)
        if not elegidos:
            flash("Selecciona al menos un participante.")
            return redirect(volver)

        conexion.execute("DELETE FROM participantes_reporte")
        for usuario_id in elegidos:
            conexion.execute(
                "INSERT INTO participantes_reporte(usuario_id) VALUES (?)",
                (int(usuario_id),),
            )

    flash("Lista de participantes guardada.")
    return redirect(volver)


@reportes.post("/reportes/<int:usuario_id>/<fecha>")
def guardar_dia(usuario_id, fecha):
    conexion = bd()
    if not puede_gestionar(conexion):
        abort(403)

    ahora = ahora_en_colombia()
    try:
        dia = date.fromisoformat(fecha)
    except ValueError:
        abort(404)
    if not es_dia_reto(dia) or dia > ahora.date():
        abort(404)

    lunes = semana_de(fecha, ahora.date())
    volver = url_for("reportes.semanal", semana=lunes.isoformat())
    accion = request.form.get("accion")
    if accion in ("registrar_pago", "adjuntar_comprobante"):
        archivo = request.files.get("comprobante")
        if not archivo:
            flash("Adjunta la captura de la transferencia.")
            return redirect(volver)
        try:
            imagen = preparar_imagen(archivo)
        except ValueError as error:
            flash(str(error))
            return redirect(volver)
        except (OSError, Image.DecompressionBombError):
            flash("Adjunta una captura válida en JPEG, PNG, WebP o HEIC.")
            return redirect(volver)

    with conexion:
        conexion.execute("BEGIN IMMEDIATE")
        if not puede_gestionar(conexion):
            abort(403)

        reporte = generar_reporte(conexion, lunes, ahora)
        persona = next((p for p in reporte["participantes"] if p["id"] == usuario_id), None)
        if persona is None:
            abort(404)
        registro = persona["dias"][dia.weekday()]
        clave = (usuario_id, dia.isoformat())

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
                (*clave, "justificado" if accion == "justificar" else None),
            )
        elif accion in ("registrar_pago", "adjuntar_comprobante"):
            if accion == "registrar_pago":
                if not registro["saldo"]:
                    abort(409)
                conexion.execute(
                    """
                    INSERT INTO ajustes_reporte(usuario_id, dia, pago_en) VALUES (?, ?, ?)
                    ON CONFLICT(usuario_id, dia) DO UPDATE SET pago_en = excluded.pago_en
                    """,
                    (*clave, ahora.timestamp()),
                )
            elif registro["pago"] is None or registro["comprobante_por"] is not None:
                abort(409)
            conexion.execute(
                """
                INSERT INTO comprobantes_pago(usuario_id, dia, adjuntado_por, imagen)
                VALUES (?, ?, ?, ?)
                """,
                (*clave, g.usuario["id"], imagen),
            )
        elif accion == "quitar_pago":
            if registro["pago"] is None:
                abort(409)
            conexion.execute(
                "UPDATE ajustes_reporte SET pago_en = NULL WHERE usuario_id = ? AND dia = ?",
                clave,
            )
            conexion.execute(
                "DELETE FROM comprobantes_pago WHERE usuario_id = ? AND dia = ?",
                clave,
            )
        else:
            abort(400)

    flash("Reporte actualizado.")
    return redirect(volver)


@reportes.get("/reportes/<int:usuario_id>/<fecha>/comprobante")
def comprobante_pago(usuario_id, fecha):
    conexion = bd()
    if not puede_gestionar(conexion):
        abort(403)
    prueba = conexion.execute(
        """
        SELECT c.imagen
        FROM comprobantes_pago c
        JOIN participantes_reporte s ON s.usuario_id = c.usuario_id
        JOIN ajustes_reporte a ON a.usuario_id = c.usuario_id AND a.dia = c.dia
        WHERE c.usuario_id = ? AND c.dia = ? AND a.pago_en IS NOT NULL
        """,
        (usuario_id, fecha),
    ).fetchone()
    if prueba is None:
        abort(404)
    return Response(prueba["imagen"], mimetype="image/jpeg")
