"""Application configuration. Sensitive values are read from environment variables (.env)."""
import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _env_bool(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name, default):
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise RuntimeError(f"Environment variable {name} must be an integer.") from exc


def _env_list(name, default):
    value = os.getenv(name, default)
    return [item.strip() for item in value.split(",") if item.strip()]


def build_mysql_uri():
    """Build the MySQL URI safely. URL.create escapes special characters in the password."""
    url = URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=_env_int("DB_PORT", 3306),
        database=os.getenv("DB_NAME", "moneta_db"),
        query={"charset": "utf8mb4"},
    )
    return url.render_as_string(hide_password=False)


def build_engine_options():
    """Connection pool settings, plus TLS for cloud databases (e.g. TiDB Cloud) when DB_SSL=true."""
    options = {"pool_pre_ping": True, "pool_recycle": 280}
    if _env_bool("DB_SSL", False):
        import certifi

        # Verify the server certificate against Mozilla's CA bundle (works on Windows, Linux and Vercel).
        options["connect_args"] = {"ssl": {"ca": certifi.where()}}
    return options


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=_env_int("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", 30))

    # JWT lives in an HttpOnly cookie (JavaScript can't read it -> safer against XSS token theft).
    # Because browsers send cookies automatically, CSRF protection (double-submit token) is required.
    JWT_TOKEN_LOCATION = ["cookies"]
    JWT_ACCESS_COOKIE_PATH = "/api/"
    JWT_COOKIE_SAMESITE = "Lax"
    JWT_COOKIE_SECURE = False  # True in production (HTTPS only)
    JWT_COOKIE_CSRF_PROTECT = True
    JWT_CSRF_CHECK_FORM = False

    # Reject request bodies larger than 1 MB.
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024

    SQLALCHEMY_DATABASE_URI = build_mysql_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # pool_pre_ping: detect dropped connections; pool_recycle: avoid MySQL's idle timeout.
    SQLALCHEMY_ENGINE_OPTIONS = build_engine_options()

    CORS_ORIGINS = _env_list("CORS_ORIGINS", "http://localhost:5173")

    DEBUG = False
    TESTING = False


class DevelopmentConfig(BaseConfig):
    DEBUG = _env_bool("FLASK_DEBUG", True)


class TestingConfig(BaseConfig):
    TESTING = True
    # Test-only dummy secrets (not used anywhere else). Long enough for HMAC-SHA256.
    SECRET_KEY = "test-only-secret-key-not-for-production-0001"
    JWT_SECRET_KEY = "test-only-jwt-secret-key-not-for-production-0001"
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_ENGINE_OPTIONS = {}


class ProductionConfig(BaseConfig):
    DEBUG = False
    JWT_COOKIE_SECURE = True


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
