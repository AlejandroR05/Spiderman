import hashlib
import secrets
from datetime import date, timedelta

from flask import (
    Blueprint,
    Response,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from PIL import Image

from core.db import bd
from services.imagenes import preparar_imagen
from services.progreso import evolucion_avatar, lunes_de, tabla_semanal
from services.reloj import DESCANSO, EJERCICIO, ahora_en_colombia, estado_del_reloj

reto = Blueprint("reto", __name__)
ORIGENES = {
    "apple": "Apple Watch",
    "garmin": "Garmin",
    "foto": "Foto al terminar",
}


@reto.get("/")
def inicio():
    ahora = ahora_en_colombia()
    dia = ahora.date().isoformat()
    conexion = bd()

    medidas = conexion.execute(
        """
        SELECT peso, estatura
        FROM medidas
        WHERE usuario_id = ?
        ORDER BY mes DESC
        LIMIT 1
        """,
        (g.usuario["id"],),
    ).fetchone()

    validados = conexion.execute(
        """
        SELECT e.dia
        FROM entrenos e
        JOIN estado_evidencias r ON r.entreno_id = e.id
        WHERE e.usuario_id = ? AND e.dia <= ? AND r.estado = 'validado'
        """,
        (g.usuario["id"], dia),
    ).fetchall()
    avatar = evolucion_avatar(medidas, (fila["dia"] for fila in validados), ahora.date())

    equipo = conexion.execute(
        """
        SELECT u.nombre, e.rondas,
               COALESCE(r.estado, CASE
                   WHEN e.id IS NULL THEN 'Sin registro'
                   WHEN e.fin_ejercicio > ? THEN 'En curso'
                   ELSE 'Falta evidencia'
               END) AS estado
        FROM usuarios u
        LEFT JOIN entrenos e ON e.usuario_id = u.id AND e.dia = ?
        LEFT JOIN estado_evidencias r ON r.entreno_id = e.id
        ORDER BY u.nombre
        """,
        (ahora.timestamp(), dia),
    ).fetchall()

    return render_template(
        "reto.html",
        dia=dia,
        equipo=equipo,
        origenes=ORIGENES,
        avatar_alto=avatar["alto"],
        avatar_ancho=avatar["ancho_actual"],
        duracion_descanso=DESCANSO,
    )


@reto.get("/posiciones")
def posiciones():
    hoy = ahora_en_colombia().date()
    elegida = request.args.get("semana")
    try:
        fecha = date.fromisoformat(elegida) if elegida else hoy
    except ValueError:
        fecha = hoy

    lunes = lunes_de(min(fecha, hoy))
    domingo = lunes + timedelta(days=6)
    siguiente = lunes + timedelta(weeks=1)
    anterior = lunes - timedelta(weeks=1) if lunes.toordinal() > 7 else None

    return render_template(
        "posiciones.html",
        posiciones=tabla_semanal(bd(), lunes, min(domingo, hoy)),
        lunes=lunes,
        domingo=domingo,
        anterior=anterior,
        siguiente=siguiente if siguiente <= hoy else None,
    )


@reto.route("/api/reloj", methods=["GET", "POST"])
def reloj():
    ahora = ahora_en_colombia()
    instante = ahora.timestamp()
    dia = ahora.date().isoformat()
    usuario_id = g.usuario["id"]
    conexion = bd()

    if request.method == "POST":
        datos = request.get_json(silent=True)
        accion = datos.get("accion") if isinstance(datos, dict) else None

        with conexion:
            if accion == "iniciar":
                conexion.execute(
                    """
                    INSERT OR IGNORE INTO entrenos(
                        usuario_id, dia, fin_ejercicio, codigo
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        usuario_id,
                        dia,
                        instante + EJERCICIO,
                        secrets.token_hex(3).upper(),
                    ),
                )
            elif accion == "descansar":
                tipo = datos.get("dominadas")
                if tipo not in ("normal", "apoyo"):
                    return jsonify(
                        error="Selecciona el tipo de dominadas de esta ronda."
                    ), 400

                cambio = conexion.execute(
                    """
                    UPDATE entrenos
                    SET fin_ejercicio = fin_ejercicio + ?,
                        fin_descanso = ?,
                        rondas = rondas + 1
                    WHERE usuario_id = ? AND dia = ?
                          AND fin_ejercicio > ? AND fin_descanso <= ?
                    """,
                    (
                        DESCANSO,
                        instante + DESCANSO,
                        usuario_id,
                        dia,
                        instante,
                        instante,
                    ),
                )
                if not cambio.rowcount:
                    return jsonify(error="Actualiza el reloj para continuar."), 409

                conexion.execute(
                    """
                    INSERT INTO rondas_dominadas(entreno_id, numero, tipo)
                    SELECT id, rondas, ? FROM entrenos
                    WHERE usuario_id = ? AND dia = ?
                    """,
                    (tipo, usuario_id, dia),
                )
            elif accion == "cancelar":
                fin_en_pantalla = datos.get("fin_ejercicio")
                if not isinstance(fin_en_pantalla, (int, float)):
                    return jsonify(error="Actualiza el reloj e intenta de nuevo."), 400

                conexion.execute("BEGIN IMMEDIATE")
                intento = conexion.execute(
                    """
                    SELECT e.id
                    FROM entrenos e
                    WHERE e.usuario_id = ? AND e.dia = ?
                          AND e.fin_ejercicio = ? AND e.fin_ejercicio > ?
                          AND NOT EXISTS (
                              SELECT 1 FROM evidencias p WHERE p.entreno_id = e.id
                          )
                    """,
                    (usuario_id, dia, fin_en_pantalla, instante),
                ).fetchone()

                if intento is None:
                    return jsonify(
                        error="El entrenamiento cambió o ya terminó. Actualiza la página."
                    ), 409

                conexion.execute(
                    "DELETE FROM rondas_dominadas WHERE entreno_id = ?",
                    (intento["id"],),
                )
                conexion.execute(
                    "DELETE FROM entrenos WHERE id = ?",
                    (intento["id"],),
                )
            else:
                return jsonify(error="Acción inválida."), 400

    entreno = conexion.execute(
        """
        SELECT e.fin_ejercicio, e.fin_descanso, e.rondas, e.codigo, r.estado,
               d.normales, d.con_apoyo, d.sin_detalle
        FROM entrenos e
        JOIN resumen_dominadas d ON d.entreno_id = e.id
        LEFT JOIN estado_evidencias r ON r.entreno_id = e.id
        WHERE e.usuario_id = ? AND e.dia = ?
        """,
        (usuario_id, dia),
    ).fetchone()

    return jsonify(
        ahora=instante,
        entreno=estado_del_reloj(entreno, instante) if entreno else None,
    )


@reto.post("/evidencia")
def subir_evidencia():
    origen = request.form.get("origen")
    archivo = request.files.get("imagen")

    try:
        if origen not in ORIGENES or not archivo:
            raise ValueError("Elige el tipo de evidencia y adjunta la imagen.")
        imagen = preparar_imagen(archivo)
    except ValueError as error:
        flash(str(error))
        return redirect(url_for("reto.inicio"))
    except (OSError, Image.DecompressionBombError):
        flash("Usa una imagen JPEG, PNG, WebP o HEIC válida.")
        return redirect(url_for("reto.inicio"))

    ahora = ahora_en_colombia()
    conexion = bd()
    with conexion:
        cambio = conexion.execute(
            """
            INSERT OR IGNORE INTO evidencias(entreno_id, origen, imagen, huella)
            SELECT id, ?, ?, ?
            FROM entrenos
            WHERE usuario_id = ? AND dia = ? AND fin_ejercicio <= ?
            """,
            (
                origen,
                imagen,
                hashlib.sha256(imagen).hexdigest(),
                g.usuario["id"],
                ahora.date().isoformat(),
                ahora.timestamp(),
            ),
        )

    if cambio.rowcount:
        flash("Evidencia guardada. Tu reto de hoy quedó validado.")
    else:
        flash(
            "Para enviar la evidencia, termina el reto de hoy y adjunta una "
            "imagen nueva. Cada reto admite una sola imagen."
        )

    return redirect(url_for("reto.inicio"))


@reto.get("/evidencia/<int:entreno_id>")
def ver_evidencia(entreno_id):
    prueba = bd().execute(
        "SELECT imagen FROM evidencias WHERE entreno_id = ?",
        (entreno_id,),
    ).fetchone()

    if prueba is None:
        abort(404)

    return Response(prueba["imagen"], mimetype="image/jpeg")


@reto.get("/confirmaciones")
def confirmaciones_grupo():
    conexion = bd()

    integrantes = conexion.execute(
        "SELECT nombre FROM usuarios ORDER BY nombre"
    ).fetchall()

    pruebas = conexion.execute(
        """
        SELECT e.id, e.dia, e.codigo, e.usuario_id, u.nombre, e.rondas,
               r.series_dominadas, r.series_flexiones, r.series_sentadillas,
               p.origen, r.necesarias, r.hechas, r.estado,
               EXISTS (
                   SELECT 1
                   FROM confirmaciones c
                   WHERE c.entreno_id = e.id AND c.usuario_id = ?
               ) AS ya_confirmo
        FROM evidencias p
        JOIN estado_evidencias r ON r.entreno_id = p.entreno_id
        JOIN entrenos e ON e.id = p.entreno_id
        JOIN usuarios u ON u.id = e.usuario_id
        WHERE r.requiere_revision = 1
        ORDER BY e.dia DESC, e.id DESC
        """,
        (g.usuario["id"],),
    ).fetchall()

    return render_template(
        "confirmaciones.html",
        integrantes=integrantes,
        pruebas=pruebas,
        origenes=ORIGENES,
    )


@reto.post("/evidencia/<int:entreno_id>/confirmar")
def confirmar_evidencia(entreno_id):
    conexion = bd()
    usuario_id = g.usuario["id"]

    with conexion:
        conexion.execute(
            """
            INSERT OR IGNORE INTO confirmaciones(entreno_id, usuario_id)
            SELECT p.entreno_id, ?
            FROM evidencias p
            JOIN entrenos e ON e.id = p.entreno_id
            JOIN estado_evidencias r ON r.entreno_id = p.entreno_id
            WHERE p.entreno_id = ? AND e.usuario_id <> ?
              AND r.requiere_revision = 1
            """,
            (usuario_id, entreno_id, usuario_id),
        )

    return redirect(url_for("reto.confirmaciones_grupo"))
