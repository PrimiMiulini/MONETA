"""All money calculations in one place. Decimal only, never float.

Definitions (used everywhere, keep them consistent):
- current balance  = opening_balance + sum(income) - sum(expense), over ALL of an account's transactions
- total liquid     = sum of current balances of all accounts (bank, cash, e-wallet, savings are all liquid)
- period income/expense/net only count transactions whose transaction_date is inside the period

Balances are always derived from transactions, never stored. Editing or deleting a transaction
therefore updates balances automatically and nothing is double-counted.
"""
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import case, extract, func

from ..constants import APP_UTC_OFFSET_HOURS
from ..extensions import db
from ..models import Account, Category, Transaction

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def to_money(value):
    """Normalize a DB result (Decimal, int, float from SQLite, or None) to a 2-decimal Decimal."""
    if value is None:
        return ZERO
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def today_local():
    return datetime.now(timezone(timedelta(hours=APP_UTC_OFFSET_HOURS))).date()


def month_bounds(year, month):
    """(first day, last day) of a month."""
    start = date(year, month, 1)
    next_start = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, next_start - timedelta(days=1)


def _signed_amount():
    return case((Transaction.type == "income", Transaction.amount), else_=-Transaction.amount)


def account_balances(user_id):
    """{account_id: current_balance} for every account of the user (accounts without transactions too)."""
    rows = db.session.execute(
        db.select(Account.id, Account.opening_balance, func.coalesce(func.sum(_signed_amount()), 0))
        .outerjoin(Transaction, Transaction.account_id == Account.id)
        .where(Account.user_id == user_id)
        .group_by(Account.id, Account.opening_balance)
    ).all()
    return {account_id: to_money(opening) + to_money(movement) for account_id, opening, movement in rows}


def accounts_with_balances(user_id):
    balances = account_balances(user_id)
    accounts = db.session.execute(
        db.select(Account).filter_by(user_id=user_id).order_by(Account.created_at, Account.id)
    ).scalars()
    result = []
    for account in accounts:
        data = account.to_dict()
        data["current_balance"] = str(balances.get(account.id, ZERO))
        result.append(data)
    return result


def period_totals(user_id, start, end):
    """Income, expense and net cash flow between start and end (both inclusive)."""
    income, expense = db.session.execute(
        db.select(
            func.coalesce(func.sum(case((Transaction.type == "income", Transaction.amount), else_=0)), 0),
            func.coalesce(func.sum(case((Transaction.type == "expense", Transaction.amount), else_=0)), 0),
        ).where(
            Transaction.user_id == user_id,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
    ).one()
    income, expense = to_money(income), to_money(expense)
    return {"income": income, "expense": expense, "net_cash_flow": income - expense}


def category_breakdown(user_id, transaction_type, start, end):
    """Totals per category, largest first, with each category's share of the total in percent."""
    rows = db.session.execute(
        db.select(Category.id, Category.name, func.sum(Transaction.amount).label("total"))
        .join(Category, Category.id == Transaction.category_id)
        .where(
            Transaction.user_id == user_id,
            Transaction.type == transaction_type,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .group_by(Category.id, Category.name)
    ).all()

    items = [{"category_id": cid, "name": name, "total": to_money(total)} for cid, name, total in rows]
    items.sort(key=lambda item: (-item["total"], item["name"]))
    grand_total = sum((item["total"] for item in items), ZERO)
    for item in items:
        share = item["total"] / grand_total * 100 if grand_total else ZERO
        item["percentage"] = share.quantize(CENT, rounding=ROUND_HALF_UP)
    return grand_total, items


def monthly_trend(user_id, end_year, end_month, months):
    """Income/expense/net for `months` consecutive months ending at end_year-end_month. Empty months = 0."""
    keys = []
    year, month = end_year, end_month
    for _ in range(months):
        keys.append((year, month))
        year, month = (year - 1, 12) if month == 1 else (year, month - 1)
    keys.reverse()

    first_day = month_bounds(*keys[0])[0]
    last_day = month_bounds(*keys[-1])[1]
    tx_year = extract("year", Transaction.transaction_date)
    tx_month = extract("month", Transaction.transaction_date)

    rows = db.session.execute(
        db.select(
            tx_year,
            tx_month,
            func.coalesce(func.sum(case((Transaction.type == "income", Transaction.amount), else_=0)), 0),
            func.coalesce(func.sum(case((Transaction.type == "expense", Transaction.amount), else_=0)), 0),
        )
        .where(
            Transaction.user_id == user_id,
            Transaction.transaction_date >= first_day,
            Transaction.transaction_date <= last_day,
        )
        .group_by(tx_year, tx_month)
    ).all()
    totals = {(int(y), int(m)): (to_money(i), to_money(e)) for y, m, i, e in rows}

    result = []
    for key in keys:
        income, expense = totals.get(key, (ZERO, ZERO))
        result.append(
            {
                "month": f"{key[0]:04d}-{key[1]:02d}",
                "income": str(income),
                "expense": str(expense),
                "net_cash_flow": str(income - expense),
            }
        )
    return result
