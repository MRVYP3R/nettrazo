"""Fábrica de la aplicación Flask."""
import os
from flask import Flask
from . import controllers, models


def create_app(db_path=None):
    app = Flask(__name__)
    app.config["DB"] = db_path or os.environ.get("NETTRAZO_DB", "nettrazo.db")
    app.config["SECRET_KEY"] = os.environ.get("NETTRAZO_SECRET", "nettrazo-local-key-2026")
    app.config["ADMIN_PIN"] = os.environ.get("NETTRAZO_PIN", "").strip()

    models.init_db(app.config["DB"])
    app.teardown_appcontext(models.close_db)
    app.register_blueprint(controllers.bp)
    return app