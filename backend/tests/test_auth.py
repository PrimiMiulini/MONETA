"""Authentication flow tests."""
from datetime import timedelta

from flask_jwt_extended import create_access_token

from app.extensions import db
from app.models import User

from .conftest import DEFAULT_USER, csrf_headers, login, register


def test_register_success(client):
    res = register(client, email="  Prama@Example.COM ")
    body = res.get_json()

    assert res.status_code == 201
    assert body["success"] is True
    assert body["data"]["user"]["email"] == "prama@example.com"
    assert "password" not in body["data"]["user"]
    assert "password_hash" not in body["data"]["user"]


def test_password_is_hashed(client, app):
    register(client)
    user = db.session.execute(db.select(User)).scalar_one()

    assert user.password_hash != DEFAULT_USER["password"]
    assert user.check_password(DEFAULT_USER["password"])


def test_register_duplicate_email_is_case_insensitive(client):
    register(client)
    res = register(client, email="PRAMA@example.com")

    assert res.status_code == 409
    assert res.get_json()["error"]["code"] == "EMAIL_ALREADY_REGISTERED"


def test_register_invalid_input(client):
    res = client.post(
        "/api/auth/register", json={"name": "A", "email": "not-an-email", "password": "short"}
    )
    error = res.get_json()["error"]

    assert res.status_code == 422
    assert error["code"] == "VALIDATION_ERROR"
    assert set(error["details"]) == {"name", "email", "password"}


def test_register_password_needs_letter_and_number(client):
    res = register(client, password="onlyletters")

    assert res.status_code == 422
    assert "password" in res.get_json()["error"]["details"]


def test_register_rejects_non_json_body(client):
    res = client.post("/api/auth/register", data="hello", content_type="text/plain")

    assert res.status_code == 400
    assert res.get_json()["success"] is False


def test_login_success_sets_secure_cookies(client):
    register(client)
    res = login(client)
    set_cookies = res.headers.getlist("Set-Cookie")
    access_cookie = next(c for c in set_cookies if c.startswith("access_token_cookie="))
    csrf_cookie = next(c for c in set_cookies if c.startswith("csrf_access_token="))

    assert res.status_code == 200
    assert res.get_json()["data"]["user"]["email"] == DEFAULT_USER["email"]
    assert "HttpOnly" in access_cookie
    assert "SameSite=Lax" in access_cookie
    assert "HttpOnly" not in csrf_cookie  # frontend must be able to read it


def test_login_wrong_password_and_unknown_email_look_the_same(client):
    register(client)
    wrong_password = login(client, password="Wrong1234")
    unknown_email = login(client, email="nobody@example.com")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.get_json() == unknown_email.get_json()


def test_me_without_token(client):
    res = client.get("/api/auth/me")

    assert res.status_code == 401
    assert res.get_json()["error"]["code"] == "AUTHENTICATION_REQUIRED"


def test_me_with_valid_token(client):
    register(client)
    login(client)
    res = client.get("/api/auth/me")

    assert res.status_code == 200
    assert res.get_json()["data"]["user"]["email"] == DEFAULT_USER["email"]


def test_me_with_expired_token(client, app):
    register(client)
    user = db.session.execute(db.select(User)).scalar_one()
    expired = create_access_token(identity=user, expires_delta=timedelta(seconds=-1))
    client.set_cookie("access_token_cookie", expired, path="/api/")
    res = client.get("/api/auth/me")

    assert res.status_code == 401
    assert res.get_json()["error"]["code"] == "TOKEN_EXPIRED"


def test_me_with_garbage_token(client):
    client.set_cookie("access_token_cookie", "not.a.jwt", path="/api/")
    res = client.get("/api/auth/me")

    assert res.status_code == 401
    assert res.get_json()["error"]["code"] == "INVALID_TOKEN"


def test_logout_requires_csrf_token(client):
    register(client)
    login(client)
    res = client.post("/api/auth/logout")

    assert res.status_code == 401
    assert res.get_json()["error"]["code"] == "CSRF_FAILED"


def test_logout_rejects_wrong_csrf_token(client):
    register(client)
    login(client)
    res = client.post("/api/auth/logout", headers={"X-CSRF-TOKEN": "forged-value"})

    assert res.status_code == 401
    assert res.get_json()["error"]["code"] == "CSRF_FAILED"


def test_logout_revokes_token_server_side(client):
    register(client)
    login(client)
    old_token = client.get_cookie("access_token_cookie", path="/api/").value

    res = client.post("/api/auth/logout", headers=csrf_headers(client))
    assert res.status_code == 200

    # Simulate an attacker who copied the token before logout.
    client.set_cookie("access_token_cookie", old_token, path="/api/")
    res = client.get("/api/auth/me")

    assert res.status_code == 401
    assert res.get_json()["error"]["code"] == "TOKEN_REVOKED"
