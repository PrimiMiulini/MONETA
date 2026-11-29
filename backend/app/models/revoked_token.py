"""Blocklist of JWTs revoked by logout (server-side revocation)."""
from ..extensions import db
from .mixins import utcnow


class RevokedToken(db.Model):
    __tablename__ = "revoked_tokens"

    id = db.Column(db.Integer, primary_key=True)
    # "jti" = unique ID inside every JWT. We store the ID, never the token itself.
    jti = db.Column(db.String(36), nullable=False, unique=True)
    token_type = db.Column(db.String(10), nullable=False)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    revoked_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    # After this time the token is expired anyway, so the row can be cleaned up.
    expires_at = db.Column(db.DateTime, nullable=False, index=True)

    @classmethod
    def is_revoked(cls, jti):
        return db.session.query(cls.id).filter_by(jti=jti).first() is not None

    def __repr__(self):
        return f"<RevokedToken id={self.id}>"
