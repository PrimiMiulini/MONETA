"""CLI command tests."""
from datetime import timedelta

import click
import pytest

from app.cli import cleanup_revoked_tokens, seed_demo_data
from app.extensions import db
from app.models import Account, RevokedToken, Transaction, User
from app.models.mixins import utcnow
from app.services.finance_service import account_balances


def test_seed_demo_creates_consistent_data(app):
    user, count = seed_demo_data("demo@example.com", "Demo12345", months=3)

    assert count > 0
    assert db.session.query(Account).filter_by(user_id=user.id).count() == 4
    assert db.session.query(Transaction).filter_by(user_id=user.id).count() == count
    assert len(account_balances(user.id)) == 4


def test_seed_demo_refuses_existing_email(app):
    seed_demo_data("demo@example.com", "Demo12345", months=1)
    with pytest.raises(click.ClickException):
        seed_demo_data("DEMO@example.com", "Demo12345", months=1)


def test_cleanup_only_removes_expired(app):
    user = User(name="Test", email="t@example.com")
    user.set_password("Secret123")
    db.session.add(user)
    db.session.flush()
    db.session.add_all(
        [
            RevokedToken(jti="a" * 36, token_type="access", user_id=user.id, expires_at=utcnow() - timedelta(minutes=1)),
            RevokedToken(jti="b" * 36, token_type="access", user_id=user.id, expires_at=utcnow() + timedelta(minutes=10)),
        ]
    )
    db.session.commit()

    assert cleanup_revoked_tokens() == 1
    assert db.session.query(RevokedToken).count() == 1
