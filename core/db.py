import os
import secrets
import sqlite3
from pathlib import Path

from flask import current_app, g


URL_TURSO = os.environ.get("TURSO_DATABASE_URL")
ERRORES_INTEGRIDAD = (sqlite3.IntegrityError,)

if URL_TURSO:
    import turso_serverless

    ERRORES_INTEGRIDAD += (turso_serverless.IntegrityError,)


def bd():
    if "bd" not in g:
        if URL_TURSO:
            g.bd = turso_serverless.connect(
                URL_TURSO, auth_token=os.environ["TURSO_AUTH_TOKEN"]
            )
            g.bd.row_factory = turso_serverless.Row
        else:
            archivo = Path(current_app.instance_path) / "reto.sqlite3"
            g.bd = sqlite3.connect(archivo)
            g.bd.row_factory = sqlite3.Row
        g.bd.execute("PRAGMA foreign_keys = ON")
    return g.bd


def cerrar_bd(_error):
    conexion = g.pop("bd", None)
    if conexion is not None:
        conexion.close()


def inicializar_bd(app):
    if not URL_TURSO:
        if os.environ.get("RENDER") == "true":
            raise RuntimeError("Configura TURSO_DATABASE_URL para usar Render.")
        Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.teardown_appcontext(cerrar_bd)

    with app.app_context():
        esquema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        conexion = bd()
        conexion.executescript(esquema)
        with conexion:
            conexion.execute(
                "INSERT OR IGNORE INTO configuracion VALUES (1, ?, ?)",
                (secrets.token_hex(32), secrets.token_urlsafe(12)),
            )
        ajustes = conexion.execute(
            "SELECT secreto, invitacion FROM configuracion WHERE id = 1"
        ).fetchone()
        app.secret_key = ajustes["secreto"]
        app.config["INVITACION"] = ajustes["invitacion"]
