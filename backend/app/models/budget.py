"""Budget plan: how a user wants to split monthly income (e.g. 50/30/20).

One plan per user. A plan has 1-8 buckets whose percentages add up to exactly 100.
- kind "spend": tracks real spending through the expense categories assigned to it.
- kind "save":  a target to set aside (savings, investing, emergency fund). Transfers are not in the
                MVP, so its progress is measured against money left over (income - expenses).
Each expense category can belong to at most one bucket of the plan.
"""
from ..constants import BUDGET_BUCKET_KINDS
from ..extensions import db
from .account import format_money
from .mixins import TimestampMixin, isoformat_utc

_KINDS_SQL = ", ".join(f"'{k}'" for k in BUDGET_BUCKET_KINDS)


class BudgetPlan(TimestampMixin, db.Model):
    __tablename__ = "budget_plans"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    # Which template it started from ("50_30_20", "custom", ...). Informational only.
    template = db.Column(db.String(30), nullable=False, default="custom")
    # Optional planned monthly income. When empty, the month's recorded income is used.
    monthly_income = db.Column(db.Numeric(15, 2), nullable=True)

    buckets = db.relationship(
        "BudgetBucket",
        order_by="BudgetBucket.position",
        cascade="all, delete-orphan",
        back_populates="plan",
        lazy="selectin",
    )

    def to_dict(self):
        return {
            "template": self.template,
            "monthly_income": format_money(self.monthly_income) if self.monthly_income is not None else None,
            "buckets": [bucket.to_dict() for bucket in self.buckets],
            "updated_at": isoformat_utc(self.updated_at),
        }


class BudgetBucket(db.Model):
    __tablename__ = "budget_buckets"
    __table_args__ = (
        db.CheckConstraint(f"kind IN ({_KINDS_SQL})", name="kind_valid"),
        db.CheckConstraint("percentage > 0 AND percentage <= 100", name="percentage_range"),
    )

    id = db.Column(db.Integer, primary_key=True)
    plan_id = db.Column(db.Integer, db.ForeignKey("budget_plans.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(50), nullable=False)
    kind = db.Column(db.String(10), nullable=False)
    percentage = db.Column(db.Numeric(5, 2), nullable=False)
    position = db.Column(db.Integer, nullable=False, default=0)

    plan = db.relationship("BudgetPlan", back_populates="buckets")
    category_links = db.relationship(
        "BudgetBucketCategory", cascade="all, delete-orphan", back_populates="bucket", lazy="selectin"
    )

    @property
    def category_ids(self):
        return sorted(link.category_id for link in self.category_links)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "kind": self.kind,
            "percentage": format_money(self.percentage),
            "category_ids": self.category_ids,
        }


class BudgetBucketCategory(db.Model):
    """Which expense category counts toward which bucket. Primary key (plan_id, category_id)
    guarantees a category sits in at most one bucket of a plan."""

    __tablename__ = "budget_bucket_categories"

    plan_id = db.Column(db.Integer, db.ForeignKey("budget_plans.id", ondelete="CASCADE"), primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True)
    bucket_id = db.Column(
        db.Integer, db.ForeignKey("budget_buckets.id", ondelete="CASCADE"), nullable=False, index=True
    )

    bucket = db.relationship("BudgetBucket", back_populates="category_links")
