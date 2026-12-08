import hashlib
from datetime import date, timedelta

from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from PIL import Image

from core.db import ERRORES_INTEGRIDAD, bd
from routes.reto import ORIGENES
from services.imagenes import preparar_imagen
from services.reloj import ahora_en_colombia

primer_dia = Blueprint("primer_dia", __name__)
EJERCICIOS = ("dominadas", "flexiones", "sentadillas")


def leer_cantidad(campo, minimo=0, por_defecto=None):
    texto = request.form.get(campo, "").strip()
    if not texto and por_defecto is not None:
        return por_defecto

    try:
        cantidad = int(texto)
    except ValueError:
        cantidad = -1

    if not minimo <= cantidad < 2**63:
        raise ValueError(
            "Usa números enteros. Las series de cada ejercicio deben ser "
            "iguales o mayores a las rondas completas."
        )
    return cantidad


@primer_dia.route("/primer-dia", methods=["GET", "POST"])
def registro():
    ayer = ahora_en_colombia().date() - timedelta(days=1)
    campos = request.form if request.method == "POST" else request.args

    try:
        por_defecto = ayer.isoformat() if request.method == "GET" else ""
        fecha = date.fromisoformat(campos.get("dia", por_defecto))
        if fecha > ayer:
            raise ValueError
    except ValueError:
        flash("Selecciona una fecha anterior a hoy.")
        return redirect(url_for("primer_dia.registro"))

    dia = fecha.isoformat()
    usuario_id = g.usuario["id"]
    conexion = bd()
    existente = conexion.execute(
        """
        SELECT e.id, e.rondas, p.estado, p.series_dominadas,
               p.series_flexiones, p.series_sentadillas
        FROM entrenos e
        LEFT JOIN estado_evidencias p ON p.entreno_id = e.id
        WHERE e.usuario_id = ? AND e.dia = ?
        """,
        (usuario_id, dia),
    ).fetchone()

    if request.method == "GET":
        return render_template(
            "primer_dia.html",
            dia=dia,
            ayer=ayer.isoformat(),
            existente=existente,
            ejercicios=EJERCICIOS,
            origenes=ORIGENES,
        )

    volver = url_for("primer_dia.registro", dia=dia)
    if existente and existente["estado"]:
        flash("Ya enviaste una evidencia para esa fecha.")
        return redirect(volver)

    origen = request.form.get("origen")
    archivo = request.files.get("imagen")

    try:
        if origen not in ORIGENES or not archivo:
            raise ValueError("Elige el tipo de evidencia y adjunta la imagen.")

        rondas = existente["rondas"] if existente else leer_cantidad("rondas")
        series = tuple(
            leer_cantidad(f"series_{ejercicio}", minimo=rondas, por_defecto=rondas)
            for ejercicio in EJERCICIOS
        )
        imagen = preparar_imagen(archivo)
        huella = hashlib.sha256(imagen).hexdigest()

        with conexion:
            if existente:
                entreno_id = existente["id"]
            else:
                entreno_id = conexion.execute(
                    """
                    INSERT INTO entrenos(usuario_id, dia, fin_ejercicio, rondas, codigo)
                    VALUES (?, ?, 0, ?, '')
                    """,
                    (usuario_id, dia, rondas),
                ).lastrowid

            conexion.execute(
                """
                INSERT INTO evidencias(entreno_id, origen, imagen, huella)
                VALUES (?, ?, ?, ?)
                """,
                (entreno_id, origen, imagen, huella),
            )
            conexion.execute(
                """
                INSERT INTO registros_atrasados(
                    entreno_id, series_dominadas, series_flexiones, series_sentadillas
                ) VALUES (?, ?, ?, ?)
                """,
                (entreno_id, *series),
            )
    except ValueError as error:
        flash(str(error))
    except (OSError, Image.DecompressionBombError):
        flash("Adjunta una imagen JPEG, PNG, WebP o HEIC válida.")
    except ERRORES_INTEGRIDAD:
        flash("Ya hay un registro para esa fecha o esa imagen ya se envió.")
    else:
        flash("Evidencia enviada. Tus compañeros pueden confirmarla en Confirmaciones.")

    return redirect(volver)