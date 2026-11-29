"""Category listing, creation and visibility tests."""
from app.cli import seed_default_categories
from app.constants import DEFAULT_CATEGORIES

from .conftest import csrf_headers

SYSTEM_COUNT = sum(len(names) for names in DEFAULT_CATEGORIES.values())


def create(client, name, category_type):
    return client.post(
        "/api/categories", json={"name": name, "type": category_type}, headers=csrf_headers(client)
    )


def test_seed_is_idempotent(app):
    assert seed_default_categories() == SYSTEM_COUNT
    assert seed_default_categories() == 0


def test_lists_system_categories(app, make_user_client):
    seed_default_categories()
    alice = make_user_client("alice@example.com")
    categories = alice.get("/api/categories").get_json()["data"]["categories"]

    assert len(categories) == SYSTEM_COUNT
    assert all(c["is_system"] for c in categories)


def test_filter_by_type(app, make_user_client):
    seed_default_categories()
    alice = make_user_client("alice@example.com")
    income = alice.get("/api/categories?type=income").get_json()["data"]["categories"]

    assert len(income) == len(DEFAULT_CATEGORIES["income"])
    assert {c["type"] for c in income} == {"income"}
    assert alice.get("/api/categories?type=savings").status_code == 422


def test_custom_category_is_private(app, make_user_client):
    seed_default_categories()
    alice = make_user_client("alice@example.com")
    bob = make_user_client("bob@example.com")
    res = create(alice, "Freelance", "income")

    assert res.status_code == 201
    assert res.get_json()["data"]["category"]["is_system"] is False

    alice_names = {c["name"] for c in alice.get("/api/categories").get_json()["data"]["categories"]}
    bob_names = {c["name"] for c in bob.get("/api/categories").get_json()["data"]["categories"]}
    assert "Freelance" in alice_names
    assert "Freelance" not in bob_names


def test_duplicate_of_system_category_rejected(app, make_user_client):
    seed_default_categories()
    alice = make_user_client("alice@example.com")
    res = create(alice, "gaji", "income")

    assert res.status_code == 409
    assert res.get_json()["error"]["code"] == "CATEGORY_EXISTS"


def test_same_name_different_type_allowed(app, make_user_client):
    alice = make_user_client("alice@example.com")
    assert create(alice, "Lain-lain", "income").status_code == 201
    assert create(alice, "Lain-lain", "expense").status_code == 201
    assert create(alice, "Lain-lain", "expense").status_code == 409


def test_create_category_validation(make_user_client):
    alice = make_user_client("alice@example.com")
    res = create(alice, "", "transfer")

    assert res.status_code == 422
    assert set(res.get_json()["error"]["details"]) == {"name", "type"}
