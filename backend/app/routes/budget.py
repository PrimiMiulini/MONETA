"""Budget plan endpoints. One plan per user; PUT replaces it as a whole in one DB transaction."""
from flask import Blueprint, request
from flask_jwt_extended import current_user, jwt_required

from ..extensions import db
from ..models import BudgetBucket, BudgetBucketCategory, BudgetPlan, Category
from ..services import finance_service as finance
from ..utils.responses import error_response, success_response
from ..utils.validators import ValidationError, get_json_body, parse_month, validate_budget_plan

budget_bp = Blueprint("budget", __name__)


def _current_plan():
    return db.session.execute(db.select(BudgetPlan).filter_by(user_id=current_user.id)).scalar_one_or_none()


@budget_bp.get("")
@jwt_required()
def get_plan():
    plan = _current_plan()
    return success_response({"plan": plan.to_dict() if plan else None})


@budget_bp.put("")
@jwt_required()
def save_plan():
    payload = validate_budget_plan(get_json_body())
    _check_categories(payload["buckets"])

    plan = _current_plan()
    if plan is None:
        plan = BudgetPlan(user_id=current_user.id)
        db.session.add(plan)
    else:
        # Replace all buckets; delete-orphan removes the old ones and their category links.
        plan.buckets.clear()
        db.session.flush()

    plan.template = payload["template"]
    plan.monthly_income = payload["monthly_income"]
    for position, data in enumerate(payload["buckets"]):
        bucket = BudgetBucket(name=data["name"], kind=data["kind"], percentage=data["percentage"], position=position)
        plan.buckets.append(bucket)
        db.session.flush()  # bucket.id and plan.id are needed for the links
        for category_id in data["category_ids"]:
            bucket.category_links.append(BudgetBucketCategory(plan_id=plan.id, category_id=category_id))

    db.session.commit()
    db.session.refresh(plan)
    return success_response({"plan": plan.to_dict()}, "Budget saved.")


@budget_bp.delete("")
@jwt_required()
def delete_plan():
    plan = _current_plan()
    if plan is None:
        return error_response("NOT_FOUND", "You don't have a budget plan yet.", 404)
    db.session.delete(plan)
    db.session.commit()
    return success_response(None, "Budget removed.")


@budget_bp.get("/summary")
@jwt_required()
def summary():
    plan = _current_plan()
    if plan is None:
        return success_response({"plan": None, "summary": None})

    errors = {}
    if "month" in request.args:
        bounds = parse_month(request.args["month"], "month", errors)
        if errors:
            raise ValidationError(errors)
        start, end = finance.month_bounds(bounds[0].year, bounds[0].month)
    else:
        today = finance.today_local()
        start, end = finance.month_bounds(today.year, today.month)

    data = finance.budget_summary(plan, current_user.id, start, end)
    data["period"] = {"start_date": start.isoformat(), "end_date": end.isoformat()}
    return success_response({"plan": plan.to_dict(), "summary": data})


def _check_categories(buckets):
    """Every linked category must be an expense category the user can see (own or system)."""
    wanted = {cid for bucket in buckets for cid in bucket["category_ids"]}
    if not wanted:
        return
    allowed = set(
        db.session.execute(
            db.select(Category.id).where(
                Category.id.in_(wanted), Category.type == "expense", Category.visible_to(current_user.id)
            )
        ).scalars()
    )
    errors = {}
    for index, bucket in enumerate(buckets):
        if any(cid not in allowed for cid in bucket["category_ids"]):
            errors[f"buckets.{index}.category_ids"] = "Category not found."
    if errors:
        raise ValidationError(errors)
