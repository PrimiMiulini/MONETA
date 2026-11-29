"""Custom Flask CLI commands.

flask seed-categories          create the default system categories (safe to run again)
flask seed-demo --email EMAIL  create a demo user with sample accounts and 6 months of transactions
flask cleanup-revoked-tokens   delete blocklist rows whose tokens have expired anyway
"""
import random
from datetime import timedelta
from decimal import Decimal

import click

from .constants import DEFAULT_CATEGORIES
from .extensions import db
from .models import Account, Category, RevokedToken, Transaction, User
from .models.mixins import utcnow
from .services.finance_service import month_bounds, today_local
from .utils.validators import ValidationError, validate_registration


def seed_default_categories():
    """Insert missing system categories. Idempotent. Returns how many were added."""
    existing = {
        (c.name, c.type)
        for c in db.session.execute(db.select(Category).where(Category.user_id.is_(None))).scalars()
    }
    created = 0
    for category_type, names in DEFAULT_CATEGORIES.items():
        for name in names:
            if (name, category_type) not in existing:
                db.session.add(Category(user_id=None, name=name, type=category_type))
                created += 1
    db.session.commit()
    return created


DEMO_ACCOUNTS = [
    ("BCA", "bank", "8500000"),
    ("Dompet", "cash", "1500000"),
    ("GoPay", "e_wallet", "3500000"),
    ("Tabungan Darurat", "savings", "15000000"),
]

# (category, account, min, max, times per month)
# Sized so cash and e-wallet balances stay positive (transfers/top-ups are not in the MVP).
DEMO_EXPENSES = [
    ("Makanan & Minuman", "BCA", 20000, 90000, 14),
    ("Makanan & Minuman", "Dompet", 10000, 35000, 4),
    ("Transportasi", "GoPay", 12000, 45000, 8),
    ("Belanja", "BCA", 75000, 650000, 3),
    ("Tagihan", "BCA", 250000, 900000, 3),
    ("Hiburan", "BCA", 40000, 250000, 2),
    ("Kesehatan", "BCA", 50000, 400000, 1),
]


def seed_demo_data(email, password, name="Demo User", months=6):
    """Create a demo user with realistic sample data. Refuses to touch an existing account."""
    payload = validate_registration({"name": name, "email": email, "password": password})
    if db.session.query(User.id).filter_by(email=payload["email"]).first():
        raise click.ClickException("A user with this email already exists. Use another email.")

    seed_default_categories()
    categories = {
        (c.name, c.type): c.id
        for c in db.session.execute(db.select(Category).where(Category.user_id.is_(None))).scalars()
    }

    user = User(name=payload["name"], email=payload["email"])
    user.set_password(payload["password"])
    db.session.add(user)
    db.session.flush()

    accounts = {}
    for account_name, account_type, opening in DEMO_ACCOUNTS:
        account = Account(
            user_id=user.id,
            account_name=account_name,
            account_type=account_type,
            opening_balance=Decimal(opening),
        )
        db.session.add(account)
        accounts[account_name] = account
    db.session.flush()

    rng = random.Random(42)  # fixed seed: the same demo data every time
    today = today_local()
    year, month = today.year, today.month
    count = 0

    for _ in range(months):
        start, end = month_bounds(year, month)
        end = min(end, today)

        def add(category, account, amount, day, description):
            nonlocal count
            category_type = "income" if (category, "income") in categories else "expense"
            db.session.add(
                Transaction(
                    user_id=user.id,
                    account_id=accounts[account].id,
                    category_id=categories[(category, category_type)],
                    type=category_type,
                    amount=Decimal(amount),
                    description=description,
                    transaction_date=day,
                )
            )
            count += 1

        add("Gaji", "BCA", 9500000, start, "Gaji bulanan")
        if rng.random() < 0.35:
            add("Bonus", "BCA", rng.randrange(500000, 2500000, 50000), start + timedelta(days=14), "Bonus proyek")
        span = (end - start).days
        for category, account, low, high, times in DEMO_EXPENSES:
            for _ in range(times):
                day = start + timedelta(days=rng.randint(0, span))
                add(category, account, rng.randrange(low, high, 500), day, None)

        year, month = (year - 1, 12) if month == 1 else (year, month - 1)

    db.session.commit()
    return user, count


def cleanup_revoked_tokens():
    """Delete blocklist rows for tokens that are already expired. Returns how many were removed."""
    removed = (
        db.session.query(RevokedToken).filter(RevokedToken.expires_at < utcnow()).delete(synchronize_session=False)
    )
    db.session.commit()
    return removed


def register_cli(app):
    @app.cli.command("seed-categories")
    def seed_categories_command():
        """Create the default system income/expense categories."""
        created = seed_default_categories()
        click.echo(f"Default categories ready ({created} added).")

    @app.cli.command("seed-demo")
    @click.option("--email", required=True, help="Email for the new demo user.")
    @click.option("--name", default="Demo User", show_default=True)
    @click.option("--months", default=6, show_default=True, type=click.IntRange(1, 24))
    @click.password_option(help="Password for the demo user (you will be prompted).")
    def seed_demo_command(email, name, months, password):
        """Create a demo user with sample accounts and transactions."""
        try:
            user, count = seed_demo_data(email, password, name=name, months=months)
        except ValidationError as exc:
            raise click.ClickException(f"Invalid input: {exc.errors}") from exc
        click.echo(f"Demo user {user.email} created with {len(DEMO_ACCOUNTS)} accounts and {count} transactions.")

    @app.cli.command("cleanup-revoked-tokens")
    def cleanup_revoked_tokens_command():
        """Remove expired entries from the token blocklist."""
        click.echo(f"Removed {cleanup_revoked_tokens()} expired revoked token(s).")
