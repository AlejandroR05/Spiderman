import os
import secrets

from flask import (Flask, abort, flash, g, jsonify, redirect, render_template, request, session, url_for,)
from routes.primer_dia import primer_dia
from core.db import bd, inicializar_bd
from routes.cuentas import cuentas
from routes.reportes import reportes
from routes.reto import reto

app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=11 * 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("RENDER") == "true",
    SPIDEY_ANIO=2026,
    SPIDEY_TITULAR=os.environ.get("SPIDEY_TITULAR", "").strip() or "Spidey Tracker",
)
inicializar_bd(app)
app.register_blueprint(cuentas)
app.register_blueprint(reto)
app.register_blueprint(primer_dia)
app.register_blueprint(reportes)

@app.get("/legal")
def aviso_legal():
    contacto = {
        "responsable": os.environ.get("SPIDEY_RESPONSABLE", "").strip(),
        "correo": os.environ.get("SPIDEY_CORREO_PRIVACIDAD", "").strip(),
        "direccion": os.environ.get("SPIDEY_DIRECCION", "").strip(),
        "telefono": os.environ.get("SPIDEY_TELEFONO", "").strip(),
    }
    return render_template("legal.html", contacto=contacto)


@app.before_request
def preparar_solicitud():
    if request.endpoint in (None, "static"):
        return

    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)

    g.usuario = bd().execute(
        "SELECT id, nombre FROM usuarios WHERE id = ?",
        (session.get("usuario_id"),),
    ).fetchone()

    if g.usuario is None and request.endpoint not in ("cuentas.acceso", "aviso_legal"):
        if request.endpoint == "reto.reloj":
            return jsonify(error="Vuelve a iniciar sesión."), 401
        return redirect(url_for("cuentas.acceso"))

    if request.method == "POST":
        token = request.headers.get("X-CSRF-Token") or request.form.get("csrf", "")
        if not secrets.compare_digest(token.encode(), session["csrf"].encode()):
            abort(403)


@app.after_request
def proteger_respuesta(respuesta):
    if request.endpoint != "static":
        respuesta.headers["Cache-Control"] = "no-store"
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    return respuesta


@app.errorhandler(413)
def archivo_demasiado_grande(_error):
    flash("La imagen debe pesar máximo 10 MB.")
    if request.endpoint == "reportes.guardar_dia":
        return redirect(url_for("reportes.semanal", semana=request.view_args["fecha"]))
    return redirect(url_for("reto.inicio"))
