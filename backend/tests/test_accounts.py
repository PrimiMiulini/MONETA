"""Account CRUD and ownership tests."""
from .conftest import csrf_headers

BCA = {"account_name": "BCA", "account_type": "bank", "opening_balance": "1500000"}


def create(client, **overrides):
    return client.post("/api/accounts", json={**BCA, **overrides}, headers=csrf_headers(client))


def test_requires_login(client):
    assert client.get("/api/accounts").status_code == 401


def test_create_account(make_user_client):
    alice = make_user_client("alice@example.com")
    res = create(alice)
    account = res.get_json()["data"]["account"]

    assert res.status_code == 201
    assert account["account_name"] == "BCA"
    assert account["opening_balance"] == "1500000.00"


def test_opening_balance_defaults_to_zero_and_stays_exact(make_user_client):
    alice = make_user_client("alice@example.com")
    cash = create(alice, account_name="Dompet", account_type="cash", opening_balance=None)
    assert cash.status_code == 422  # null is not a number

    res = alice.post(
        "/api/accounts",
        json={"account_name": "Dompet", "account_type": "cash"},
        headers=csrf_headers(alice),
    )
    assert res.get_json()["data"]["account"]["opening_balance"] == "0.00"

    res = create(alice, account_name="GoPay", account_type="e_wallet", opening_balance="0.10")
    assert res.get_json()["data"]["account"]["opening_balance"] == "0.10"


def test_create_account_validation(make_user_client):
    alice = make_user_client("alice@example.com")
    res = create(alice, account_name="  ", account_type="crypto", opening_balance="12.345")
    details = res.get_json()["error"]["details"]

    assert res.status_code == 422
    assert set(details) == {"account_name", "account_type", "opening_balance"}


def test_negative_opening_balance_rejected(make_user_client):
    alice = make_user_client("alice@example.com")
    res = create(alice, opening_balance=-5)

    assert res.status_code == 422
    assert "opening_balance" in res.get_json()["error"]["details"]


def test_duplicate_account_name(make_user_client):
    alice = make_user_client("alice@example.com")
    create(alice)
    res = create(alice)

    assert res.status_code == 409
    assert res.get_json()["error"]["code"] == "ACCOUNT_NAME_TAKEN"


def test_user_id_in_body_is_ignored(make_user_client):
    alice = make_user_client("alice@example.com")
    bob = make_user_client("bob@example.com")
    create(alice, user_id=2)  # try to create it for Bob

    assert bob.get("/api/accounts").get_json()["data"]["accounts"] == []
    assert len(alice.get("/api/accounts").get_json()["data"]["accounts"]) == 1


def test_update_account_partially(make_user_client):
    alice = make_user_client("alice@example.com")
    account_id = create(alice).get_json()["data"]["account"]["id"]
    res = alice.put(
        f"/api/accounts/{account_id}", json={"account_name": "BCA Utama"}, headers=csrf_headers(alice)
    )
    account = res.get_json()["data"]["account"]

    assert res.status_code == 200
    assert account["account_name"] == "BCA Utama"
    assert account["opening_balance"] == "1500000.00"


def test_update_with_empty_body_rejected(make_user_client):
    alice = make_user_client("alice@example.com")
    account_id = create(alice).get_json()["data"]["account"]["id"]
    res = alice.put(f"/api/accounts/{account_id}", json={}, headers=csrf_headers(alice))

    assert res.status_code == 422


def test_delete_account(make_user_client):
    alice = make_user_client("alice@example.com")
    account_id = create(alice).get_json()["data"]["account"]["id"]

    assert alice.delete(f"/api/accounts/{account_id}", headers=csrf_headers(alice)).status_code == 200
    assert alice.get(f"/api/accounts/{account_id}").status_code == 404


def test_other_user_cannot_read_update_or_delete(make_user_client):
    alice = make_user_client("alice@example.com")
    bob = make_user_client("bob@example.com")
    account_id = create(alice).get_json()["data"]["account"]["id"]
    url = f"/api/accounts/{account_id}"

    assert bob.get("/api/accounts").get_json()["data"]["accounts"] == []
    assert bob.get(url).status_code == 404
    assert bob.put(url, json={"account_name": "Hacked"}, headers=csrf_headers(bob)).status_code == 404
    assert bob.delete(url, headers=csrf_headers(bob)).status_code == 404

    still_there = alice.get(url).get_json()["data"]["account"]
    assert still_there["account_name"] == "BCA"
