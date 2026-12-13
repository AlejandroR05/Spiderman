import hashlib
import secrets
from datetime import timedelta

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
from services.progreso import evolucion_avatar, tabla_semanal
from services.reloj import (
    AVISO_EVIDENCIA, DESCANSO, EJERCICIO, FIN_RETO, INICIO_RETO, ahora_en_colombia,
    cierre_evidencia, es_dia_reto, estado_del_reloj, puede_recibir_evidencia,
)
from services.reportes import MULTA, pesos, saldo_usuario, semana_de

reto = Blueprint("reto", __name__)
ORIGENES = {
    "apple": "Apple Watch",
    "garmin": "Garmin",
    "foto": "Foto al terminar",
}


@reto.get("/")
def inicio():
    ahora = ahora_en_colombia()
    hoy = ahora.date()
    dia = hoy.isoformat()
    usuario_id = g.usuario["id"]
    conexion = bd()

    medidas = conexion.execute(
        """
        SELECT peso, estatura
        FROM medidas
        WHERE usuario_id = ?
        ORDER BY mes DESC
        LIMIT 1
        """,
        (usuario_id,),
    ).fetchone()

    validados = conexion.execute(
        """
        SELECT e.dia
        FROM entrenos e
        JOIN evidencias_registradas r ON r.entreno_id = e.id
        WHERE e.usuario_id = ? AND e.dia <= ? AND r.estado = 'validado'
        """,
        (usuario_id, dia),
    ).fetchall()
    avatar = evolucion_avatar(medidas, (fila["dia"] for fila in validados), hoy)
    numero_dia = (hoy - INICIO_RETO).days + 1 if INICIO_RETO <= hoy <= FIN_RETO else None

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
        LEFT JOIN evidencias_registradas r ON r.entreno_id = e.id
        ORDER BY u.nombre
        """,
        (ahora.timestamp(), dia),
    ).fetchall()

    return render_template(
        "reto.html",
        dia=dia,
        equipo=equipo,
        origenes=ORIGENES,
        avatar=avatar,
        numero_dia=numero_dia,
        saldo=saldo_usuario(conexion, usuario_id, ahora),
        pesos=pesos,
        duracion_descanso=DESCANSO,
    )


@reto.get("/reglas")
def reglas():
    return render_template("reglas.html", inicio=INICIO_RETO, fin=FIN_RETO, multa=pesos(MULTA))


@reto.get("/posiciones")
def posiciones():
    hoy = ahora_en_colombia().date()
    lunes = semana_de(request.args.get("semana"), hoy)
    sabado = lunes + timedelta(days=5)

    return render_template(
        "posiciones.html",
        posiciones=tabla_semanal(bd(), lunes, min(sabado, hoy)),
        lunes=lunes,
        sabado=sabado,
        anterior=lunes - timedelta(weeks=1) if lunes > INICIO_RETO else None,
        siguiente=lunes + timedelta(weeks=1) if lunes < semana_de(None, hoy) else None,
    )


@reto.route("/api/reloj", methods=["GET", "POST"])
def reloj():
    ahora = ahora_en_colombia()
    instante = ahora.timestamp()
    hoy = ahora.date()
    dia = hoy.isoformat()
    usuario_id = g.usuario["id"]
    conexion = bd()

    if request.method == "POST":
        datos = request.get_json(silent=True)
        accion = datos.get("accion") if isinstance(datos, dict) else None

        with conexion:
            if accion == "iniciar":
                if not puede_recibir_evidencia(hoy, ahora):
                    return jsonify(error=AVISO_EVIDENCIA), 409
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
        SELECT e.id, e.fin_ejercicio, e.fin_descanso, e.rondas, e.codigo, r.estado,
               d.normales, d.con_apoyo, d.sin_detalle
        FROM entrenos e
        JOIN resumen_dominadas d ON d.entreno_id = e.id
        LEFT JOIN evidencias_registradas r ON r.entreno_id = e.id
        WHERE e.usuario_id = ? AND e.dia = ?
        """,
        (usuario_id, dia),
    ).fetchone()

    return jsonify(
        ahora=instante,
        dia=dia,
        cierre_evidencia=cierre_evidencia(hoy).timestamp() if es_dia_reto(hoy) else None,
        descanso_semanal=INICIO_RETO <= hoy <= FIN_RETO and hoy.weekday() == 6,
        evidencia_url=(
            url_for("reto.ver_evidencia", entreno_id=entreno["id"])
            if entreno and entreno["estado"] == "validado" else None
        ),
        entreno=estado_del_reloj(entreno, instante) if entreno else None,
    )


@reto.post("/evidencia")
def subir_evidencia():
    campos = request.form
    ahora = ahora_en_colombia()
    hoy = ahora.date()
    if campos.get("dia") != hoy.isoformat() or not puede_recibir_evidencia(hoy, ahora):
        flash(AVISO_EVIDENCIA)
        return redirect(url_for("reto.inicio"))

    origen = campos.get("origen")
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

    conexion = bd()
    with conexion:
        cambio = conexion.execute(
            """
            INSERT OR IGNORE INTO evidencias(entreno_id, origen, imagen, huella, estado)
            SELECT id, ?, ?, ?, 'validado'
            FROM entrenos
            WHERE usuario_id = ? AND dia = ? AND fin_ejercicio > 0 AND fin_ejercicio <= ?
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


@reto.get("/evidencias")
def evidencias_del_equipo():
    pruebas = bd().execute(
        """
        SELECT e.id, e.dia, e.codigo, e.usuario_id, e.rondas, e.fin_ejercicio,
               u.nombre, p.origen, p.series_dominadas, p.series_flexiones,
               p.series_sentadillas
        FROM evidencias_registradas p
        JOIN entrenos e ON e.id = p.entreno_id
        JOIN usuarios u ON u.id = e.usuario_id
        ORDER BY e.dia DESC, e.id DESC
        """,
    ).fetchall()
    return render_template(
        "confirmaciones.html",
        pruebas=pruebas,
        origenes=ORIGENES,
        hoy=ahora_en_colombia().date().isoformat(),
    )


@reto.get("/confirmaciones")
def confirmaciones_grupo():
    return redirect(url_for("reto.evidencias_del_equipo"))
