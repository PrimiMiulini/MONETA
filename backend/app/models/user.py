"""User model."""
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from .mixins import TimestampMixin, isoformat_utc


class User(TimestampMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    # Always stored lowercase (normalized in the validator). UNIQUE prevents duplicate accounts.
    email = db.Column(db.String(255), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        # Never include password_hash in API output.
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "created_at": isoformat_utc(self.created_at),
        }

    def __repr__(self):
        return f"<User id={self.id}>"
