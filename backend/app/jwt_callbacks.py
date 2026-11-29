"""Flask-JWT-Extended callbacks: how users map to tokens, revocation, and JSON error responses."""
from .extensions import db
from .models import RevokedToken, User
from .utils.responses import error_response


def register_jwt_callbacks(jwt):
    @jwt.user_identity_loader
    def user_identity(user):
        # The JWT "sub" claim must be a string.
        return str(user.id)

    @jwt.user_lookup_loader
    def user_lookup(_jwt_header, jwt_payload):
        try:
            user_id = int(jwt_payload["sub"])
        except (KeyError, TypeError, ValueError):
            return None
        return db.session.get(User, user_id)

    @jwt.token_in_blocklist_loader
    def is_token_revoked(_jwt_header, jwt_payload):
        return RevokedToken.is_revoked(jwt_payload["jti"])

    @jwt.unauthorized_loader
    def missing_token(reason):
        # Also called when the CSRF token is missing or wrong on POST/PUT/PATCH/DELETE.
        if "CSRF" in reason:
            return error_response("CSRF_FAILED", "Missing or invalid CSRF token.", 401)
        return error_response("AUTHENTICATION_REQUIRED", "Authentication required.", 401)

    @jwt.invalid_token_loader
    def invalid_token(_reason):
        return error_response("INVALID_TOKEN", "Invalid authentication token.", 401)

    @jwt.expired_token_loader
    def expired_token(_jwt_header, _jwt_payload):
        return error_response("TOKEN_EXPIRED", "Your session has expired. Please log in again.", 401)

    @jwt.revoked_token_loader
    def revoked_token(_jwt_header, _jwt_payload):
        return error_response("TOKEN_REVOKED", "This session has been logged out. Please log in again.", 401)

    @jwt.user_lookup_error_loader
    def user_not_found(_jwt_header, _jwt_payload):
        return error_response("INVALID_TOKEN", "Invalid authentication token.", 401)
