"""Dashboard calculations checked against hand-computed numbers."""
import pytest

from app.cli import seed_default_categories
from app.extensions import db
from app.models import Category

from .conftest import csrf_headers


def post(client, url, body):
    res = client.post(url, json=body, headers=csrf_headers(client))
    assert res.status_code == 201, res.get_json()
    return res.get_json()["data"]


def cat(name):
    return db.session.execute(db.select(Category.id).filter_by(name=name, user_id=None)).scalar_one()


@pytest.fixture
def alice(app, make_user_client):
    """
    BCA   opening 1.000.000 | GoPay opening 100.000
    2026-10-10 expense Belanja        200.000,00  (BCA)
    2026-11-01 income  Gaji         5.000.000,00  (BCA)
    2026-11-05 expense Makanan         25.000,50  (BCA)
    2026-11-20 expense Transportasi    74.999,50  (GoPay)

    BCA   = 1.000.000 + 5.000.000 - 200.000 - 25.000,50 = 5.774.999,50
    GoPay =   100.000 - 74.999,50                       =    25.000,50
    Liquid                                              = 5.800.000,00
    """
    seed_default_categories()
    client = make_user_client("alice@example.com")
    bca = post(client, "/api/accounts", {"account_name": "BCA", "account_type": "bank", "opening_balance": "1000000"})
    gopay = post(client, "/api/accounts", {"account_name": "GoPay", "account_type": "e_wallet", "opening_balance": "100000"})
    client.bca, client.gopay = bca["account"]["id"], gopay["account"]["id"]

    for body in [
        {"type": "expense", "amount": "200000", "account_id": client.bca, "category_id": cat("Belanja"), "transaction_date": "2026-10-10"},
        {"type": "income", "amount": "5000000", "account_id": client.bca, "category_id": cat("Gaji"), "transaction_date": "2026-11-01"},
        {"type": "expense", "amount": "25000.50", "account_id": client.bca, "category_id": cat("Makanan & Minuman"), "transaction_date": "2026-11-05"},
        {"type": "expense", "amount": "74999.50", "account_id": client.gopay, "category_id": cat("Transportasi"), "transaction_date": "2026-11-20"},
    ]:
        client.last_tx = post(client, "/api/transactions", body)["transaction"]["id"]
    return client


def data(client, url):
    res = client.get(url)
    assert res.status_code == 200, res.get_json()
    return res.get_json()["data"]


def test_summary_for_november(alice):
    d = data(alice, "/api/dashboard/summary?month=2026-11")
    balances = {a["account_name"]: a["current_balance"] for a in d["accounts"]}

    assert d["period"] == {"start_date": "2026-11-01", "end_date": "2026-11-30"}
    assert d["income"] == "5000000.00"
    assert d["expense"] == "100000.00"
    assert d["net_cash_flow"] == "4900000.00"
    assert balances == {"BCA": "5774999.50", "GoPay": "25000.50"}
    assert d["total_liquid_assets"] == "5800000.00"


def test_balances_ignore_period_but_totals_do_not(alice):
    d = data(alice, "/api/dashboard/summary?month=2026-10")

    assert d["expense"] == "200000.00"
    assert d["income"] == "0.00"
    assert d["total_liquid_assets"] == "5800000.00"  # balance is all-time


def test_custom_date_range(alice):
    d = data(alice, "/api/dashboard/summary?start_date=2026-11-01&end_date=2026-11-10")
    assert d["expense"] == "25000.50"


def test_balance_updates_after_edit_and_delete(alice):
    url = f"/api/transactions/{alice.last_tx}"  # the GoPay 74.999,50 expense
    alice.put(url, json={"amount": "100000"}, headers=csrf_headers(alice))
    accounts = data(alice, "/api/accounts")["accounts"]
    assert {a["account_name"]: a["current_balance"] for a in accounts}["GoPay"] == "0.00"

    alice.delete(url, headers=csrf_headers(alice))
    d = data(alice, "/api/dashboard/summary?month=2026-11")
    assert d["total_liquid_assets"] == "5874999.50"


def test_category_breakdown(alice):
    d = data(alice, "/api/dashboard/categories?type=expense&month=2026-11")

    assert d["total"] == "100000.00"
    assert [(c["name"], c["total"], c["percentage"]) for c in d["categories"]] == [
        ("Transportasi", "74999.50", "75.00"),
        ("Makanan & Minuman", "25000.50", "25.00"),
    ]


def test_empty_breakdown(alice):
    d = data(alice, "/api/dashboard/categories?type=income&month=2026-09")
    assert d["total"] == "0.00" and d["categories"] == []


def test_monthly_trend_includes_empty_months(alice):
    months = data(alice, "/api/dashboard/monthly?months=3&end_month=2026-11")["months"]

    assert months == [
        {"month": "2026-09", "income": "0.00", "expense": "0.00", "net_cash_flow": "0.00"},
        {"month": "2026-10", "income": "0.00", "expense": "200000.00", "net_cash_flow": "-200000.00"},
        {"month": "2026-11", "income": "5000000.00", "expense": "100000.00", "net_cash_flow": "4900000.00"},
    ]


def test_monthly_trend_crosses_year_boundary(alice):
    months = data(alice, "/api/dashboard/monthly?months=14&end_month=2027-01")["months"]
    assert months[0]["month"] == "2025-12" and months[-1]["month"] == "2027-01"


def test_other_user_sees_nothing(alice, make_user_client):
    bob = make_user_client("bob@example.com")
    d = data(bob, "/api/dashboard/summary?month=2026-11")

    assert d["income"] == d["expense"] == "0.00"
    assert d["accounts"] == [] and d["total_liquid_assets"] == "0.00"
    assert data(bob, "/api/dashboard/categories?month=2026-11")["categories"] == []


@pytest.mark.parametrize(
    "url",
    [
        "/api/dashboard/summary?month=2026-13",
        "/api/dashboard/summary?month=2026-11&start_date=2026-11-01&end_date=2026-11-02",
        "/api/dashboard/summary?start_date=2026-11-01",
        "/api/dashboard/categories?type=transfer",
        "/api/dashboard/monthly?months=99",
        "/api/dashboard/monthly?months=0",
    ],
)
def test_invalid_params(alice, url):
    assert alice.get(url).status_code == 422


def test_requires_login(client):
    assert client.get("/api/dashboard/summary").status_code == 401
