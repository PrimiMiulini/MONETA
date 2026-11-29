"""Authentication endpoints: register, login, current user, logout."""
from datetime import datetime, timezone

from flask import Blueprint
from flask_jwt_extended import (
    create_access_token,
    current_user,
    get_jwt,
    jwt_required,
    set_access_cookies,
    unset_jwt_cookies,
)
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from ..models import RevokedToken, User
from ..utils.responses import error_response, success_response
from ..utils.validators import get_json_body, validate_login, validate_registration

auth_bp = Blueprint("auth", __name__)

# Used when the email doesn't exist, so the response time doesn't reveal which emails are registered.
_DUMMY_PASSWORD_HASH = generate_password_hash("moneta-timing-dummy")


@auth_bp.post("/register")
def register():
    payload = validate_registration(get_json_body())

    if db.session.query(User.id).filter_by(email=payload["email"]).first():
        return _email_taken()

    user = User(name=payload["name"], email=payload["email"])
    user.set_password(payload["password"])
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        # Two requests registered the same email at the same moment.
        db.session.rollback()
        return _email_taken()

    return success_response({"user": user.to_dict()}, "Registration successful.", 201)


@auth_bp.post("/login")
def login():
    payload = validate_login(get_json_body())
    user = db.session.execute(
        db.select(User).filter_by(email=payload["email"])
    ).scalar_one_or_none()

    if user is None:
        check_password_hash(_DUMMY_PASSWORD_HASH, payload["password"])
        return _invalid_credentials()
    if not user.check_password(payload["password"]):
        return _invalid_credentials()

    access_token = create_access_token(identity=user)
    response, status = success_response({"user": user.to_dict()}, "Login successful.")
    # Sets the HttpOnly access cookie plus a readable csrf_access_token cookie.
    set_access_cookies(response, access_token)
    return response, status


@auth_bp.get("/me")
@jwt_required()
def me():
    return success_response({"user": current_user.to_dict()})


@auth_bp.post("/logout")
@jwt_required()
def logout():
    claims = get_jwt()
    expires_at = datetime.fromtimestamp(claims["exp"], tz=timezone.utc).replace(tzinfo=None)

    db.session.add(
        RevokedToken(
            jti=claims["jti"],
            token_type=claims["type"],
            user_id=current_user.id,
            expires_at=expires_at,
        )
    )
    try:
        db.session.commit()
    except IntegrityError:
        # Already revoked by a parallel request; the end result is the same.
        db.session.rollback()

    response, status = success_response(None, "Logged out.")
    unset_jwt_cookies(response)
    return response, status


def _email_taken():
    return error_response("EMAIL_ALREADY_REGISTERED", "An account with this email already exists.", 409)


def _invalid_credentials():
    # Same message for unknown email and wrong password.
    return error_response("INVALID_CREDENTIALS", "Invalid email or password.", 401)
