"""Dashboard analytics. Period = ?month=YYYY-MM, or ?start_date=&end_date=, default: current month (WIB)."""
from flask import Blueprint, request
from flask_jwt_extended import current_user, jwt_required

from ..constants import CATEGORY_TYPES
from ..services import finance_service as finance
from ..utils.responses import success_response
from ..utils.validators import ValidationError, parse_date, parse_month, parse_positive_int

dashboard_bp = Blueprint("dashboard", __name__)

MONTHS_DEFAULT, MONTHS_MAX = 6, 24


@dashboard_bp.get("/summary")
@jwt_required()
def summary():
    start, end = _parse_period(request.args)
    totals = finance.period_totals(current_user.id, start, end)
    accounts = finance.accounts_with_balances(current_user.id)
    total_liquid = sum((finance.to_money(a["current_balance"]) for a in accounts), finance.ZERO)

    return success_response(
        {
            "period": {"start_date": start.isoformat(), "end_date": end.isoformat()},
            "income": str(totals["income"]),
            "expense": str(totals["expense"]),
            "net_cash_flow": str(totals["net_cash_flow"]),
            "accounts": accounts,
            "total_liquid_assets": str(total_liquid),
        }
    )


@dashboard_bp.get("/categories")
@jwt_required()
def categories():
    errors = {}
    transaction_type = request.args.get("type", "expense")
    if transaction_type not in CATEGORY_TYPES:
        errors["type"] = f"Must be one of: {', '.join(CATEGORY_TYPES)}."
    start, end = _parse_period(request.args, errors)

    total, items = finance.category_breakdown(current_user.id, transaction_type, start, end)
    return success_response(
        {
            "period": {"start_date": start.isoformat(), "end_date": end.isoformat()},
            "type": transaction_type,
            "total": str(total),
            "categories": [
                {**item, "total": str(item["total"]), "percentage": str(item["percentage"])}
                for item in items
            ],
        }
    )


@dashboard_bp.get("/monthly")
@jwt_required()
def monthly():
    errors = {}
    months = parse_positive_int(request.args.get("months", str(MONTHS_DEFAULT)), "months", errors)
    if months and months > MONTHS_MAX:
        errors["months"] = f"Must be at most {MONTHS_MAX}."

    if "end_month" in request.args:
        bounds = parse_month(request.args["end_month"], "end_month", errors)
        end_year, end_month = (bounds[0].year, bounds[0].month) if bounds else (None, None)
    else:
        today = finance.today_local()
        end_year, end_month = today.year, today.month

    if errors:
        raise ValidationError(errors)
    return success_response({"months": finance.monthly_trend(current_user.id, end_year, end_month, months)})


def _parse_period(args, errors=None):
    """Returns (start, end), both inclusive. Raises ValidationError on bad input."""
    errors = {} if errors is None else errors
    start = end = None

    if "month" in args:
        if "start_date" in args or "end_date" in args:
            errors["month"] = "Use either month or start_date/end_date, not both."
        else:
            bounds = parse_month(args["month"], "month", errors)
            if bounds:
                start, end = finance.month_bounds(bounds[0].year, bounds[0].month)
    elif "start_date" in args or "end_date" in args:
        if "start_date" not in args or "end_date" not in args:
            errors["start_date"] = "start_date and end_date must be sent together."
        else:
            start = parse_date(args["start_date"], "start_date", errors)
            end = parse_date(args["end_date"], "end_date", errors)
            if start and end and start > end:
                errors["end_date"] = "Must be on or after start_date."
    else:
        today = finance.today_local()
        start, end = finance.month_bounds(today.year, today.month)

    if errors:
        raise ValidationError(errors)
    return start, end
