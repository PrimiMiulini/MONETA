"""Transaction CRUD, validation and ownership tests."""
import pytest

from app.cli import seed_default_categories
from app.extensions import db
from app.models import Category

from .conftest import csrf_headers


def post(client, url, body):
    return client.post(url, json=body, headers=csrf_headers(client))


def put(client, url, body):
    return client.put(url, json=body, headers=csrf_headers(client))


def category_id(name):
    return db.session.execute(db.select(Category.id).filter_by(name=name, user_id=None)).scalar_one()


@pytest.fixture
def alice(app, make_user_client):
    seed_default_categories()
    client = make_user_client("alice@example.com")
    res = post(client, "/api/accounts", {"account_name": "BCA", "account_type": "bank"})
    client.account_id = res.get_json()["data"]["account"]["id"]
    return client


@pytest.fixture
def bob(make_user_client):
    client = make_user_client("bob@example.com")
    res = post(client, "/api/accounts", {"account_name": "Mandiri", "account_type": "bank"})
    client.account_id = res.get_json()["data"]["account"]["id"]
    return client


def tx(client, **overrides):
    body = {
        "type": "expense",
        "amount": "25000",
        "account_id": client.account_id,
        "category_id": category_id("Makanan & Minuman"),
        "transaction_date": "2026-11-28",
        "description": "Makan siang",
    }
    return post(client, "/api/transactions", {**body, **overrides})


def test_create_transaction(alice):
    res = tx(alice)
    data = res.get_json()["data"]["transaction"]

    assert res.status_code == 201
    assert data["amount"] == "25000.00"
    assert data["transaction_date"] == "2026-11-28"
    assert data["category"]["name"] == "Makanan & Minuman"
    assert data["account"]["account_name"] == "BCA"


@pytest.mark.parametrize("amount", ["0", 0, "-100", "abc", "10.555", True, None])
def test_invalid_amount(alice, amount):
    res = tx(alice, amount=amount)

    assert res.status_code == 422
    assert "amount" in res.get_json()["error"]["details"]


@pytest.mark.parametrize("value", ["28-11-2026", "2026-02-30", "20261128", "", 20261128])
def test_invalid_date(alice, value):
    res = tx(alice, transaction_date=value)

    assert res.status_code == 422
    assert "transaction_date" in res.get_json()["error"]["details"]


def test_invalid_type(alice):
    res = tx(alice, type="transfer")
    assert "type" in res.get_json()["error"]["details"]


def test_category_type_must_match(alice):
    res = tx(alice, type="income")  # "Makanan & Minuman" is an expense category

    assert res.status_code == 422
    assert "category_id" in res.get_json()["error"]["details"]


def test_cannot_use_other_users_account(alice, bob):
    res = tx(alice, account_id=bob.account_id)

    assert res.status_code == 422
    assert res.get_json()["error"]["details"]["account_id"] == "Account not found."


def test_cannot_use_other_users_custom_category(alice, bob):
    res = post(bob, "/api/categories", {"name": "Rahasia Bob", "type": "expense"})
    bob_category = res.get_json()["data"]["category"]["id"]

    res = tx(alice, category_id=bob_category)
    assert res.get_json()["error"]["details"]["category_id"] == "Category not found."


def test_list_filters_and_pagination(alice):
    tx(alice, transaction_date="2026-10-05")
    tx(alice, transaction_date="2026-11-01")
    tx(alice, type="income", amount="5000000", category_id=category_id("Gaji"), transaction_date="2026-11-25")

    def ids(query):
        return alice.get(f"/api/transactions{query}").get_json()["data"]

    assert ids("")["pagination"]["total"] == 3
    assert ids("?month=2026-11")["pagination"]["total"] == 2
    assert ids("?type=income")["pagination"]["total"] == 1
    assert ids("?start_date=2026-10-01&end_date=2026-10-31")["pagination"]["total"] == 1

    page = ids("?per_page=2&page=2")
    assert len(page["transactions"]) == 1
    assert page["pagination"]["pages"] == 2

    newest_first = [t["transaction_date"] for t in ids("")["transactions"]]
    assert newest_first == sorted(newest_first, reverse=True)


@pytest.mark.parametrize(
    "query", ["?month=2026-13", "?type=x", "?per_page=500", "?start_date=2026-11-10&end_date=2026-11-01"]
)
def test_invalid_filters(alice, query):
    assert alice.get(f"/api/transactions{query}").status_code == 422


def test_list_only_shows_own_transactions(alice, bob):
    tx(alice)
    assert bob.get("/api/transactions").get_json()["data"]["pagination"]["total"] == 0


def test_update_transaction(alice):
    tx_id = tx(alice).get_json()["data"]["transaction"]["id"]
    res = put(alice, f"/api/transactions/{tx_id}", {"amount": "30000.50", "description": ""})
    data = res.get_json()["data"]["transaction"]

    assert res.status_code == 200
    assert data["amount"] == "30000.50"
    assert data["description"] is None


def test_update_type_only_must_still_match_category(alice):
    tx_id = tx(alice).get_json()["data"]["transaction"]["id"]

    res = put(alice, f"/api/transactions/{tx_id}", {"type": "income"})
    assert res.status_code == 422

    res = put(alice, f"/api/transactions/{tx_id}", {"type": "income", "category_id": category_id("Gaji")})
    assert res.status_code == 200


def test_delete_transaction(alice):
    tx_id = tx(alice).get_json()["data"]["transaction"]["id"]

    assert alice.delete(f"/api/transactions/{tx_id}", headers=csrf_headers(alice)).status_code == 200
    assert alice.get(f"/api/transactions/{tx_id}").status_code == 404


def test_other_user_cannot_touch_transaction(alice, bob):
    tx_id = tx(alice).get_json()["data"]["transaction"]["id"]
    url = f"/api/transactions/{tx_id}"

    assert bob.get(url).status_code == 404
    assert put(bob, url, {"amount": "1"}).status_code == 404
    assert bob.delete(url, headers=csrf_headers(bob)).status_code == 404
    assert alice.get(url).get_json()["data"]["transaction"]["amount"] == "25000.00"


def test_account_with_transactions_cannot_be_deleted(alice):
    tx(alice)
    res = alice.delete(f"/api/accounts/{alice.account_id}", headers=csrf_headers(alice))

    assert res.status_code == 409
    assert res.get_json()["error"]["code"] == "ACCOUNT_HAS_TRANSACTIONS"
