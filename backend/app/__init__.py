"""MONETA application factory."""
import os

from flask import Flask
from werkzeug.exceptions import HTTPException

from config import config_by_name

from .extensions import cors, db, jwt, migrate
from .jwt_callbacks import register_jwt_callbacks
from .utils.responses import error_response
from .utils.validators import ValidationError

PLACEHOLDER_PREFIX = "change-me"


def create_app(config_name=None):
    config_name = config_name or os.getenv("APP_ENV", "development")
    if config_name not in config_by_name:
        raise RuntimeError(f"Unknown APP_ENV '{config_name}'. Use: {', '.join(config_by_name)}.")

    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])
    _validate_config(app)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    register_jwt_callbacks(jwt)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
    )

    # Import models so Flask-Migrate/Alembic can detect them.
    from . import models  # noqa: F401
    from .cli import register_cli
    from .routes import register_blueprints

    register_blueprints(app)
    register_cli(app)
    _register_error_handlers(app)
    return app


def _validate_config(app):
    """Fail fast with a clear message instead of starting with missing/placeholder secrets."""
    if app.config["TESTING"]:
        return

    problems = []
    for key in ("SECRET_KEY", "JWT_SECRET_KEY"):
        value = app.config.get(key)
        if not value or value.startswith(PLACEHOLDER_PREFIX):
            problems.append(key)
    if not os.getenv("DB_USER"):
        problems.append("DB_USER")

    if problems:
        raise RuntimeError(
            "Missing or placeholder environment variables: "
            + ", ".join(problems)
            + ". Set them in backend/.env (see .env.example)."
        )


def _register_error_handlers(app):
    @app.errorhandler(ValidationError)
    def handle_validation_error(exc):
        return error_response("VALIDATION_ERROR", "Some fields are invalid.", 422, details=exc.errors)

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc):
        code = exc.name.upper().replace(" ", "_")
        return error_response(code, exc.description, exc.code)

    @app.errorhandler(Exception)
    def handle_unexpected_exception(exc):
        # Full traceback goes to the server log only; the client gets a generic message.
        app.logger.exception("Unhandled exception")
        return error_response("INTERNAL_SERVER_ERROR", "An unexpected error occurred.", 500)
