"""Application factory: create_app() builds and returns the Flask app."""
import os

from flask import Flask
from flask_wtf import CSRFProtect

from . import db as database
from .config import Config

# Every POST without a valid CSRF token is rejected with 400.
csrf = CSRFProtect()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # A known default key would let anyone forge a login cookie.
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is not set. Copy .env.example to .env and fill it in.")

    os.makedirs(os.path.dirname(app.config["DATABASE_PATH"]), exist_ok=True)

    csrf.init_app(app)
    database.init_app(app)

    from .routes.auth import bp as auth_bp
    app.register_blueprint(auth_bp)

    from .routes.checkin import bp as checkin_bp
    app.register_blueprint(checkin_bp)

    from .routes.kids import bp as kids_bp
    app.register_blueprint(kids_bp)

    from .routes.export import bp as export_bp
    app.register_blueprint(export_bp)

    return app
