import hashlib
from datetime import date

from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from PIL import Image

from core.db import ERRORES_INTEGRIDAD, bd
from routes.reto import ORIGENES
from services.imagenes import preparar_imagen
from services.reloj import AVISO_EVIDENCIA, ahora_en_colombia, puede_recibir_evidencia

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
    campos = request.form if request.method == "POST" else request.args
    ahora = ahora_en_colombia()
    hoy = ahora.date()

    try:
        por_defecto = hoy.isoformat() if request.method == "GET" else ""
        fecha = date.fromisoformat(campos.get("dia", por_defecto))
        if fecha > hoy:
            raise ValueError
    except ValueError:
        flash("Elige hoy o una fecha anterior.")
        return redirect(url_for("primer_dia.registro"))

    dia = fecha.isoformat()
    usuario_id = g.usuario["id"]
    conexion = bd()
    existente = conexion.execute(
        """
        SELECT e.id, e.rondas, e.fin_ejercicio, p.estado, p.series_dominadas,
               p.series_flexiones, p.series_sentadillas
        FROM entrenos e
        LEFT JOIN evidencias_registradas p ON p.entreno_id = e.id
        WHERE e.usuario_id = ? AND e.dia = ?
        """,
        (usuario_id, dia),
    ).fetchone()

    tiene_evidencia = bool(existente and existente["estado"])
    admite_evidencia = puede_recibir_evidencia(fecha, ahora)
    de_reloj = bool(existente and existente["fin_ejercicio"] > 0)
    en_curso = de_reloj and existente["fin_ejercicio"] > ahora.timestamp()

    if request.method == "GET":
        return render_template(
            "primer_dia.html",
            dia=dia,
            hoy=hoy.isoformat(),
            existente=existente,
            tiene_evidencia=tiene_evidencia,
            admite_evidencia=admite_evidencia,
            aviso_evidencia=AVISO_EVIDENCIA,
            de_reloj=de_reloj,
            en_curso=en_curso,
            ejercicios=EJERCICIOS,
            origenes=ORIGENES,
        )

    volver = url_for("primer_dia.registro", dia=dia)
    if not tiene_evidencia and not admite_evidencia:
        flash(AVISO_EVIDENCIA)
        return redirect(volver)
    if en_curso:
        flash("Termina el entrenamiento con el temporizador antes de guardar la evidencia.")
        return redirect(volver)

    accion = "editar" if tiene_evidencia else "subir"
    if request.form.get("accion", "subir") != accion:
        flash("El registro cambió. Vuelve a consultar la fecha.")
        return redirect(volver)

    try:
        rondas = existente["rondas"] if de_reloj else leer_cantidad("rondas")
        series = tuple(
            leer_cantidad(f"series_{ejercicio}", minimo=rondas, por_defecto=rondas)
            for ejercicio in EJERCICIOS
        )

        if not tiene_evidencia:
            if not de_reloj and request.form.get("minutos_completos") != "si":
                raise ValueError("Confirma que completaste los 20 minutos de ejercicio.")
            origen = request.form.get("origen")
            archivo = request.files.get("imagen")
            if origen not in ORIGENES or not archivo:
                raise ValueError("Elige el tipo de evidencia y adjunta la imagen.")
            imagen = preparar_imagen(archivo)
            huella = hashlib.sha256(imagen).hexdigest()

        with conexion:
            if existente:
                entreno_id = existente["id"]
                if not de_reloj:
                    conexion.execute(
                        "UPDATE entrenos SET rondas = ? WHERE id = ?",
                        (rondas, entreno_id),
                    )
            else:
                entreno_id = conexion.execute(
                    """
                    INSERT INTO entrenos(usuario_id, dia, fin_ejercicio, rondas, codigo)
                    VALUES (?, ?, 0, ?, '')
                    """,
                    (usuario_id, dia, rondas),
                ).lastrowid

            if not tiene_evidencia:
                conexion.execute(
                    """
                    INSERT INTO evidencias(entreno_id, origen, imagen, huella, estado)
                    VALUES (?, ?, ?, ?, 'validado')
                    """,
                    (entreno_id, origen, imagen, huella),
                )

            conexion.execute(
                """
                INSERT INTO registros_atrasados(
                    entreno_id, series_dominadas, series_flexiones, series_sentadillas
                ) VALUES (?, ?, ?, ?)
                ON CONFLICT(entreno_id) DO UPDATE SET
                    series_dominadas = excluded.series_dominadas,
                    series_flexiones = excluded.series_flexiones,
                    series_sentadillas = excluded.series_sentadillas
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
        flash(
            "Cantidades guardadas." if tiene_evidencia
            else "Evidencia guardada. Este día ya suma en el reto."
        )

    return redirect(volver)
