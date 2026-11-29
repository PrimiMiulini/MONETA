"""Income/expense transaction. Transfers between accounts are NOT part of the MVP."""
from ..constants import CATEGORY_TYPES
from ..extensions import db
from .account import format_money
from .mixins import TimestampMixin, isoformat_utc

_TYPES_SQL = ", ".join(f"'{t}'" for t in CATEGORY_TYPES)


class Transaction(TimestampMixin, db.Model):
    __tablename__ = "transactions"
    __table_args__ = (
        db.CheckConstraint(f"type IN ({_TYPES_SQL})", name="type_valid"),
        db.CheckConstraint("amount > 0", name="amount_positive"),
        db.Index("ix_transactions_user_id_transaction_date", "user_id", "transaction_date"),
    )

    id = db.Column(db.Integer, primary_key=True)
    # Stored explicitly so every query can filter by owner directly.
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    # RESTRICT: an account/category that still has transactions cannot be deleted.
    account_id = db.Column(
        db.Integer, db.ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    category_id = db.Column(
        db.Integer, db.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    type = db.Column(db.String(10), nullable=False)
    amount = db.Column(db.Numeric(15, 2), nullable=False)
    description = db.Column(db.String(255), nullable=True)
    transaction_date = db.Column(db.Date, nullable=False)

    account = db.relationship("Account", lazy="joined")
    category = db.relationship("Category", lazy="joined")

    def to_dict(self):
        return {
            "id": self.id,
            "type": self.type,
            "amount": format_money(self.amount),
            "description": self.description,
            "transaction_date": self.transaction_date.isoformat(),
            "account": {"id": self.account.id, "account_name": self.account.account_name},
            "category": {"id": self.category.id, "name": self.category.name, "is_system": self.category.is_system},
            "created_at": isoformat_utc(self.created_at),
            "updated_at": isoformat_utc(self.updated_at),
        }

    def __repr__(self):
        return f"<Transaction id={self.id}>"
