import hashlib

from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from PIL import Image

from core.db import ERRORES_INTEGRIDAD, bd
from routes.reto import ORIGENES
from services.imagenes import preparar_imagen

primer_dia = Blueprint("primer_dia", __name__)
FECHA = "2026-12-07"


@primer_dia.route("/primer-dia", methods=["GET", "POST"])
def registro():
    conexion = bd()
    usuario_id = g.usuario["id"]
    existente = conexion.execute(
        """
        SELECT e.id, p.estado
        FROM entrenos e
        LEFT JOIN revision_grupal p ON p.entreno_id = e.id
        WHERE e.usuario_id = ? AND e.dia = ?
        """,
        (usuario_id, FECHA),
    ).fetchone()

    if request.method == "GET":
        return render_template(
            "primer_dia.html", existente=existente, origenes=ORIGENES
        )

    if existente:
        flash("Ya tienes un registro para el 7 de diciembre.")
        return redirect(url_for("primer_dia.registro"))

    origen = request.form.get("origen")
    archivo = request.files.get("imagen")
    try:
        if origen not in ORIGENES or not archivo:
            raise ValueError("Elige el tipo de evidencia y adjunta la imagen.")
        imagen = preparar_imagen(archivo)

        with conexion:
            # El reloj queda en cero porque la sesión ocurrió fuera de la app.
            entreno_id = conexion.execute(
                """
                INSERT INTO entrenos(usuario_id, dia, fin_ejercicio, codigo)
                VALUES (?, ?, 0, '')
                """,
                (usuario_id, FECHA),
            ).lastrowid
            conexion.execute(
                """
                INSERT INTO evidencias(entreno_id, origen, imagen, huella)
                VALUES (?, ?, ?, ?)
                """,
                (entreno_id, origen, imagen, hashlib.sha256(imagen).hexdigest()),
            )
    except ValueError as error:
        flash(str(error))
    except (OSError, Image.DecompressionBombError):
        flash("Adjunta una imagen JPEG, PNG, WebP o HEIC válida.")
    except ERRORES_INTEGRIDAD:
        flash("Ya existe un registro para ese día o esa imagen ya se envió.")
    else:
        flash("Registro del primer día enviado. Queda pendiente de revisión.")

    return redirect(url_for("primer_dia.registro"))
