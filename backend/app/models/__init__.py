"""SQLAlchemy models.

Every model must be imported here so Flask-Migrate can detect it when generating migrations.
"""
from .account import Account
from .budget import BudgetBucket, BudgetBucketCategory, BudgetPlan
from .category import Category
from .revoked_token import RevokedToken
from .transaction import Transaction
from .user import User

__all__ = [
    "Account",
    "BudgetBucket",
    "BudgetBucketCategory",
    "BudgetPlan",
    "Category",
    "RevokedToken",
    "Transaction",
    "User",
]
