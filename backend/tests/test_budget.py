"""Budget plan tests: validation, ownership and hand-checked numbers."""
import pytest

from app.cli import seed_default_categories
from app.extensions import db
from app.models import Category

from .conftest import csrf_headers


def cat(name):
    return db.session.execute(db.select(Category.id).filter_by(name=name, user_id=None)).scalar_one()


def put(client, body):
    return client.put("/api/budget", json=body, headers=csrf_headers(client))


def plan_50_30_20(**overrides):
    return {
        "template": "50_30_20",
        "buckets": [
            {"name": "Needs", "kind": "spend", "percentage": "50", "category_ids": [cat("Makanan & Minuman"), cat("Tagihan")]},
            {"name": "Wants", "kind": "spend", "percentage": 30, "category_ids": [cat("Hiburan")]},
            {"name": "Savings", "kind": "save", "percentage": "20", "category_ids": []},
        ],
        **overrides,
    }


@pytest.fixture
def alice(app, make_user_client):
    seed_default_categories()
    client = make_user_client("alice@example.com")
    res = client.post("/api/accounts", json={"account_name": "BCA", "account_type": "bank"}, headers=csrf_headers(client))
    client.account_id = res.get_json()["data"]["account"]["id"]
    return client


def add_tx(client, kind, amount, category, day="2026-11-10"):
    res = client.post(
        "/api/transactions",
        json={"type": kind, "amount": amount, "account_id": client.account_id, "category_id": cat(category), "transaction_date": day},
        headers=csrf_headers(client),
    )
    assert res.status_code == 201, res.get_json()


def test_no_plan_yet(alice):
    assert alice.get("/api/budget").get_json()["data"]["plan"] is None
    assert alice.get("/api/budget/summary").get_json()["data"]["summary"] is None


def test_save_and_read_plan(alice):
    res = put(alice, plan_50_30_20())
    plan = res.get_json()["data"]["plan"]

    assert res.status_code == 200
    assert [b["percentage"] for b in plan["buckets"]] == ["50.00", "30.00", "20.00"]
    assert plan["buckets"][0]["category_ids"] == sorted([cat("Makanan & Minuman"), cat("Tagihan")])
    assert alice.get("/api/budget").get_json()["data"]["plan"]["template"] == "50_30_20"


def test_replacing_plan_moves_a_category_between_buckets(alice):
    put(alice, plan_50_30_20())
    body = plan_50_30_20(template="custom")
    body["buckets"][0]["category_ids"] = [cat("Makanan & Minuman")]
    body["buckets"][1]["category_ids"] = [cat("Hiburan"), cat("Tagihan")]
    res = put(alice, body)

    assert res.status_code == 200
    assert cat("Tagihan") in res.get_json()["data"]["plan"]["buckets"][1]["category_ids"]


def test_percentages_must_total_100(alice):
    body = plan_50_30_20()
    body["buckets"][2]["percentage"] = "19.99"
    res = put(alice, body)

    assert res.status_code == 422
    assert "100" in res.get_json()["error"]["details"]["buckets"]


def test_thirds_with_cents_are_allowed(alice):
    body = {
        "template": "custom",
        "buckets": [
            {"name": "A", "kind": "spend", "percentage": "33.33"},
            {"name": "B", "kind": "spend", "percentage": "33.33"},
            {"name": "C", "kind": "save", "percentage": "33.34"},
        ],
    }
    assert put(alice, body).status_code == 200


@pytest.mark.parametrize(
    "mutate, field",
    [
        (lambda b: b["buckets"][0].update(percentage="0"), "buckets.0.percentage"),
        (lambda b: b["buckets"][0].update(percentage="150"), "buckets.0.percentage"),
        (lambda b: b["buckets"][0].update(percentage="10.555"), "buckets.0.percentage"),
        (lambda b: b["buckets"][1].update(name="needs"), "buckets.1.name"),
        (lambda b: b["buckets"][1].update(kind="invest"), "buckets.1.kind"),
        (lambda b: b["buckets"][2].update(category_ids=[1]), "buckets.2.category_ids"),
        (lambda b: b["buckets"][1].update(category_ids=b["buckets"][0]["category_ids"][:1]), "buckets.1.category_ids"),
        (lambda b: b.update(monthly_income="-5"), "monthly_income"),
        (lambda b: b.update(template="50/30/20"), "template"),
        (lambda b: b.update(buckets=[]), "buckets"),
    ],
)
def test_invalid_plans(alice, mutate, field):
    body = plan_50_30_20()
    mutate(body)
    res = put(alice, body)

    assert res.status_code == 422
    assert field in res.get_json()["error"]["details"]


def test_too_many_buckets(alice):
    body = {"buckets": [{"name": f"B{i}", "kind": "spend", "percentage": "11.11"} for i in range(9)]}
    assert "buckets" in put(alice, body).get_json()["error"]["details"]


def test_income_category_or_other_users_category_rejected(alice, make_user_client):
    body = plan_50_30_20()
    body["buckets"][0]["category_ids"] = [cat("Gaji")]  # income category
    assert put(alice, body).get_json()["error"]["details"]["buckets.0.category_ids"] == "Category not found."

    bob = make_user_client("bob@example.com")
    res = bob.post("/api/categories", json={"name": "Rahasia", "type": "expense"}, headers=csrf_headers(bob))
    body["buckets"][0]["category_ids"] = [res.get_json()["data"]["category"]["id"]]
    assert put(alice, body).status_code == 422


def test_plans_are_private(alice, make_user_client):
    put(alice, plan_50_30_20())
    bob = make_user_client("bob@example.com")

    assert bob.get("/api/budget").get_json()["data"]["plan"] is None
    assert bob.delete("/api/budget", headers=csrf_headers(bob)).status_code == 404
    assert alice.get("/api/budget").get_json()["data"]["plan"] is not None


def test_summary_uses_recorded_income(alice):
    """
    Income 10.000.000 | Makanan 1.200.000,50 + Tagihan 800.000 (Needs) | Hiburan 3.500.000 (Wants)
    Belanja 99.999,50 (not in any bucket)
    Needs   50% = 5.000.000 -> spent 2.000.000,50 -> remaining 2.999.999,50
    Wants   30% = 3.000.000 -> spent 3.500.000    -> remaining  -500.000
    Savings 20% = 2.000.000 target; left over = 10.000.000 - 5.600.000 = 4.400.000
    """
    put(alice, plan_50_30_20())
    add_tx(alice, "income", "10000000", "Gaji")
    add_tx(alice, "expense", "1200000.50", "Makanan & Minuman")
    add_tx(alice, "expense", "800000", "Tagihan")
    add_tx(alice, "expense", "3500000", "Hiburan")
    add_tx(alice, "expense", "99999.50", "Belanja")
    add_tx(alice, "expense", "777", "Hiburan", day="2026-10-31")  # other month, ignored

    s = alice.get("/api/budget/summary?month=2026-11").get_json()["data"]["summary"]
    needs, wants, savings = s["buckets"]

    assert s["income_base"] == "10000000.00" and s["income_source"] == "recorded"
    assert (needs["allocated"], needs["spent"], needs["remaining"]) == ("5000000.00", "2000000.50", "2999999.50")
    assert (wants["allocated"], wants["spent"], wants["remaining"]) == ("3000000.00", "3500000.00", "-500000.00")
    assert savings["allocated"] == "2000000.00" and "spent" not in savings
    assert s["unassigned_expense"] == "99999.50"
    assert s["total_expense"] == "5600000.00"
    assert s["left_over"] == "4400000.00"
    assert s["save_target"] == "2000000.00"


def test_summary_uses_planned_income_when_set(alice):
    put(alice, plan_50_30_20(monthly_income="7500000"))
    s = alice.get("/api/budget/summary?month=2026-11").get_json()["data"]["summary"]

    assert s["income_source"] == "planned"
    assert [b["allocated"] for b in s["buckets"]] == ["3750000.00", "2250000.00", "1500000.00"]


def test_delete_plan(alice):
    put(alice, plan_50_30_20())
    assert alice.delete("/api/budget", headers=csrf_headers(alice)).status_code == 200
    assert alice.get("/api/budget").get_json()["data"]["plan"] is None


def test_requires_login(client):
    assert client.get("/api/budget").status_code == 401
