"""Financial account (bank, cash, e-wallet, savings). Each account belongs to exactly one user."""
from decimal import Decimal

from ..constants import ACCOUNT_TYPES
from ..extensions import db
from .mixins import TimestampMixin, isoformat_utc

_TYPES_SQL = ", ".join(f"'{t}'" for t in ACCOUNT_TYPES)


class Account(TimestampMixin, db.Model):
    __tablename__ = "accounts"
    __table_args__ = (
        db.UniqueConstraint("user_id", "account_name", name="uq_accounts_user_id_account_name"),
        db.CheckConstraint(f"account_type IN ({_TYPES_SQL})", name="account_type_valid"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    account_name = db.Column(db.String(100), nullable=False)
    account_type = db.Column(db.String(20), nullable=False)
    # Exact decimal, never float. Current balance = opening_balance + income - expense (Milestone 4/5).
    opening_balance = db.Column(db.Numeric(15, 2), nullable=False, default=Decimal("0.00"))

    def to_dict(self):
        return {
            "id": self.id,
            "account_name": self.account_name,
            "account_type": self.account_type,
            # Money is sent as a string so no precision is lost in JSON.
            "opening_balance": format_money(self.opening_balance),
            "created_at": isoformat_utc(self.created_at),
            "updated_at": isoformat_utc(self.updated_at),
        }

    def __repr__(self):
        return f"<Account id={self.id}>"


def format_money(value):
    return str(Decimal(value).quantize(Decimal("0.01")))
