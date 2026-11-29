"""Shared pytest fixtures. Tests use an in-memory SQLite DB via TestingConfig.

db.create_all() is fine here because test databases are throwaway;
the real MySQL schema is always managed by Flask-Migrate.
"""
import pytest

from app import create_app
from app.extensions import db

DEFAULT_USER = {"name": "Prama Test", "email": "prama@example.com", "password": "Secret123"}


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_user_client(app):
    """Factory: returns a test client already registered and logged in as the given email."""

    def _make(email):
        user_client = app.test_client()
        register(user_client, email=email)
        login(user_client, email=email)
        return user_client

    return _make


def register(client, **overrides):
    return client.post("/api/auth/register", json={**DEFAULT_USER, **overrides})


def login(client, email=DEFAULT_USER["email"], password=DEFAULT_USER["password"]):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def csrf_headers(client):
    cookie = client.get_cookie("csrf_access_token")
    return {"X-CSRF-TOKEN": cookie.value} if cookie else {}
