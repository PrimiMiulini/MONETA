"""SQLAlchemy models.

Every model must be imported here so Flask-Migrate can detect it when generating migrations.
"""
from .account import Account
from .category import Category
from .revoked_token import RevokedToken
from .transaction import Transaction
from .user import User

__all__ = ["Account", "Category", "RevokedToken", "Transaction", "User"]
