"""Transaction CRUD with ownership checks on the transaction, its account and its category."""
from flask import Blueprint, abort, request
from flask_jwt_extended import current_user, jwt_required

from ..constants import CATEGORY_TYPES
from ..extensions import db
from ..models import Account, Category, Transaction
from ..utils.responses import success_response
from ..utils.validators import (
    ValidationError,
    get_json_body,
    parse_date,
    parse_month,
    parse_positive_int,
    validate_transaction,
)

transactions_bp = Blueprint("transactions", __name__)

PER_PAGE_DEFAULT, PER_PAGE_MAX = 20, 100


@transactions_bp.get("")
@jwt_required()
def list_transactions():
    query = db.select(Transaction).filter_by(user_id=current_user.id)
    query, page, per_page = _apply_filters(query, request.args)
    query = query.order_by(Transaction.transaction_date.desc(), Transaction.id.desc())

    result = db.paginate(query, page=page, per_page=per_page, error_out=False)
    return success_response(
        {
            "transactions": [t.to_dict() for t in result.items],
            "pagination": {
                "page": result.page,
                "per_page": result.per_page,
                "total": result.total,
                "pages": result.pages,
            },
        }
    )


@transactions_bp.post("")
@jwt_required()
def create_transaction():
    payload = validate_transaction(get_json_body())
    _check_account_and_category(payload["account_id"], payload["category_id"], payload["type"])

    transaction = Transaction(user_id=current_user.id, **payload)
    db.session.add(transaction)
    db.session.commit()
    return success_response({"transaction": transaction.to_dict()}, "Transaction created.", 201)


@transactions_bp.get("/<int:transaction_id>")
@jwt_required()
def get_transaction(transaction_id):
    return success_response({"transaction": _get_owned_transaction(transaction_id).to_dict()})


@transactions_bp.put("/<int:transaction_id>")
@jwt_required()
def update_transaction(transaction_id):
    transaction = _get_owned_transaction(transaction_id)
    payload = validate_transaction(get_json_body(), partial=True)

    # Validate the final combination (e.g. changing only "type" must still match the category).
    _check_account_and_category(
        payload.get("account_id", transaction.account_id),
        payload.get("category_id", transaction.category_id),
        payload.get("type", transaction.type),
    )
    for field, value in payload.items():
        setattr(transaction, field, value)
    db.session.commit()
    return success_response({"transaction": transaction.to_dict()}, "Transaction updated.")


@transactions_bp.delete("/<int:transaction_id>")
@jwt_required()
def delete_transaction(transaction_id):
    db.session.delete(_get_owned_transaction(transaction_id))
    db.session.commit()
    return success_response(None, "Transaction deleted.")


def _get_owned_transaction(transaction_id):
    transaction = db.session.execute(
        db.select(Transaction).filter_by(id=transaction_id, user_id=current_user.id)
    ).scalar_one_or_none()
    if transaction is None:
        abort(404, description="Transaction not found.")
    return transaction


def _check_account_and_category(account_id, category_id, transaction_type):
    errors = {}
    account = db.session.execute(
        db.select(Account.id).filter_by(id=account_id, user_id=current_user.id)
    ).first()
    if account is None:
        errors["account_id"] = "Account not found."

    category = db.session.execute(
        db.select(Category).where(Category.id == category_id, Category.visible_to(current_user.id))
    ).scalar_one_or_none()
    if category is None:
        errors["category_id"] = "Category not found."
    elif category.type != transaction_type:
        errors["category_id"] = f"This is an {category.type} category; transaction type is {transaction_type}."

    if errors:
        raise ValidationError(errors)


def _apply_filters(query, args):
    errors = {}

    if "type" in args:
        if args["type"] not in CATEGORY_TYPES:
            errors["type"] = f"Must be one of: {', '.join(CATEGORY_TYPES)}."
        else:
            query = query.filter_by(type=args["type"])
    for field in ("account_id", "category_id"):
        if field in args:
            value = parse_positive_int(args[field], field, errors)
            if value:
                query = query.filter_by(**{field: value})
    if "month" in args:
        bounds = parse_month(args["month"], "month", errors)
        if bounds:
            query = query.where(
                Transaction.transaction_date >= bounds[0], Transaction.transaction_date < bounds[1]
            )
    start = parse_date(args["start_date"], "start_date", errors) if "start_date" in args else None
    end = parse_date(args["end_date"], "end_date", errors) if "end_date" in args else None
    if start and end and start > end:
        errors["end_date"] = "Must be on or after start_date."
    if start:
        query = query.where(Transaction.transaction_date >= start)
    if end:
        query = query.where(Transaction.transaction_date <= end)

    page = parse_positive_int(args.get("page", "1"), "page", errors) or 1
    per_page = parse_positive_int(args.get("per_page", str(PER_PAGE_DEFAULT)), "per_page", errors)
    if per_page and per_page > PER_PAGE_MAX:
        errors["per_page"] = f"Must be at most {PER_PAGE_MAX}."

    if errors:
        raise ValidationError(errors)
    return query, page, per_page or PER_PAGE_DEFAULT
