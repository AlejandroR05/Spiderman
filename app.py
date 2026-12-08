import os
import secrets

import click
from flask import (Flask, abort, flash, g, jsonify, redirect, request, session, url_for,)
from routes.primer_dia import primer_dia
from core.db import bd, inicializar_bd
from routes.cuentas import cuentas
from routes.reto import reto

app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=11 * 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("RENDER") == "true",
)
inicializar_bd(app)
app.register_blueprint(cuentas)
app.register_blueprint(reto)
app.register_blueprint(primer_dia)

@app.before_request
def preparar_solicitud():
    if request.endpoint in (None, "static"):
        return

    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)

    g.usuario = bd().execute(
        "SELECT id, nombre, organizador FROM usuarios WHERE id = ?",
        (session.get("usuario_id"),),
    ).fetchone()

    if g.usuario is None and request.endpoint != "cuentas.acceso":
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
    return redirect(url_for("reto.inicio"))


@app.cli.command("invitacion")
def mostrar_invitacion():
    click.echo(app.config["INVITACION"])


@app.cli.command("organizador")
@click.argument("usuario")
def dar_permiso(usuario):
    conexion = bd()
    with conexion:
        cambio = conexion.execute(
            "UPDATE usuarios SET organizador = 1 WHERE nombre = ?",
            (usuario.strip().lower(),),
        )
    if not cambio.rowcount:
        raise click.ClickException("Primero crea esa cuenta en la app.")
    click.echo(f"{usuario} ya puede revisar evidencias.")
