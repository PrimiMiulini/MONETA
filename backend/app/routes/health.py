"""Health endpoints: is the API up, and can it reach the database?"""
from flask import Blueprint, current_app
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from ..extensions import db
from ..utils.responses import error_response, success_response

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health():
    return success_response({"service": "moneta-api", "status": "ok"})


@health_bp.get("/health/db")
def health_db():
    try:
        db.session.execute(text("SELECT 1"))
        data = {"database": "connected"}

        # Extra details only in debug mode, to avoid leaking server info in production.
        if current_app.debug and db.engine.dialect.name == "mysql":
            row = db.session.execute(
                text(
                    "SELECT DATABASE() AS name, "
                    "@@character_set_database AS charset, "
                    "@@collation_database AS collation"
                )
            ).mappings().one()
            data.update(name=row["name"], charset=row["charset"], collation=row["collation"])

        return success_response(data)
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Database health check failed")
        return error_response("DATABASE_UNAVAILABLE", "Database connection failed.", 503)
