"""Income/expense categories.

user_id IS NULL  -> shared system category (seeded with `flask seed-categories`, read-only for users)
user_id = <id>   -> custom category, visible only to that user
"""
from ..constants import CATEGORY_TYPES
from ..extensions import db
from .mixins import isoformat_utc, utcnow

_TYPES_SQL = ", ".join(f"'{t}'" for t in CATEGORY_TYPES)


class Category(db.Model):
    __tablename__ = "categories"
    __table_args__ = (
        db.UniqueConstraint("user_id", "name", "type", name="uq_categories_user_id_name_type"),
        db.CheckConstraint(f"type IN ({_TYPES_SQL})", name="type_valid"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name = db.Column(db.String(50), nullable=False)
    type = db.Column(db.String(10), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    @property
    def is_system(self):
        return self.user_id is None

    @classmethod
    def visible_to(cls, user_id):
        """Query filter: system categories plus the user's own."""
        return db.or_(cls.user_id.is_(None), cls.user_id == user_id)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "is_system": self.is_system,
            "created_at": isoformat_utc(self.created_at),
        }

    def __repr__(self):
        return f"<Category id={self.id}>"
