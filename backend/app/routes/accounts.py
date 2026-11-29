"""Account CRUD. Every query is filtered by the logged-in user, so users never see others' accounts."""
from flask import Blueprint, abort
from flask_jwt_extended import current_user, jwt_required
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import Account, Transaction
from ..services.finance_service import account_balances, accounts_with_balances
from ..utils.responses import error_response, success_response
from ..utils.validators import get_json_body, validate_account

accounts_bp = Blueprint("accounts", __name__)


@accounts_bp.get("")
@jwt_required()
def list_accounts():
    return success_response({"accounts": accounts_with_balances(current_user.id)})


@accounts_bp.post("")
@jwt_required()
def create_account():
    payload = validate_account(get_json_body())
    if _name_taken(payload["account_name"]):
        return _name_taken_response()

    # user_id always comes from the token, never from the request body.
    account = Account(user_id=current_user.id, **payload)
    db.session.add(account)
    if not _commit():
        return _name_taken_response()
    return success_response({"account": _with_balance(account)}, "Account created.", 201)


@accounts_bp.get("/<int:account_id>")
@jwt_required()
def get_account(account_id):
    account = _get_owned_account(account_id)
    return success_response({"account": _with_balance(account)})


@accounts_bp.put("/<int:account_id>")
@jwt_required()
def update_account(account_id):
    account = _get_owned_account(account_id)
    payload = validate_account(get_json_body(), partial=True)

    new_name = payload.get("account_name")
    if new_name and _name_taken(new_name, exclude_id=account.id):
        return _name_taken_response()

    for field, value in payload.items():
        setattr(account, field, value)
    if not _commit():
        return _name_taken_response()
    return success_response({"account": _with_balance(account)}, "Account updated.")


@accounts_bp.delete("/<int:account_id>")
@jwt_required()
def delete_account(account_id):
    account = _get_owned_account(account_id)
    has_transactions = db.session.execute(
        db.select(Transaction.id).filter_by(account_id=account.id).limit(1)
    ).first()
    if has_transactions:
        return error_response(
            "ACCOUNT_HAS_TRANSACTIONS",
            "This account still has transactions. Delete or move them first.",
            409,
        )
    db.session.delete(account)
    db.session.commit()
    return success_response(None, "Account deleted.")


def _with_balance(account):
    data = account.to_dict()
    data["current_balance"] = str(account_balances(current_user.id)[account.id])
    return data


def _get_owned_account(account_id):
    account = db.session.execute(
        db.select(Account).filter_by(id=account_id, user_id=current_user.id)
    ).scalar_one_or_none()
    if account is None:
        # 404 (not 403) so other users can't tell whether the ID exists.
        abort(404, description="Account not found.")
    return account


def _name_taken(name, exclude_id=None):
    query = db.select(Account.id).filter_by(user_id=current_user.id, account_name=name)
    if exclude_id is not None:
        query = query.where(Account.id != exclude_id)
    return db.session.execute(query).first() is not None


def _commit():
    try:
        db.session.commit()
        return True
    except IntegrityError:
        db.session.rollback()
        return False


def _name_taken_response():
    return error_response("ACCOUNT_NAME_TAKEN", "You already have an account with this name.", 409)
