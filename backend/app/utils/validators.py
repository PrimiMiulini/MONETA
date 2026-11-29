"""Input validation helpers. Each validator returns clean data or raises ValidationError."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from flask import request
from werkzeug.exceptions import BadRequest

from ..constants import ACCOUNT_TYPES, BUDGET_BUCKET_KINDS, BUDGET_MAX_BUCKETS, CATEGORY_TYPES, MONEY_MAX

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
NAME_MIN, NAME_MAX = 2, 100
EMAIL_MAX = 255
PASSWORD_MIN, PASSWORD_MAX = 8, 128


class ValidationError(Exception):
    """Raised with a {field: message} dict; turned into a 422 response by the app."""

    def __init__(self, errors):
        super().__init__("Validation failed")
        self.errors = errors


def get_json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise BadRequest("Request body must be a JSON object.")
    return data


def _required_string(data, field, errors):
    value = data.get(field)
    if value is None or (isinstance(value, str) and value.strip() == ""):
        errors[field] = "This field is required."
        return None
    if not isinstance(value, str):
        errors[field] = "Must be a string."
        return None
    return value


def normalize_email(value):
    return value.strip().lower()


def _validate_email(data, errors):
    email = _required_string(data, "email", errors)
    if email is None:
        return None
    email = normalize_email(email)
    if len(email) > EMAIL_MAX or not EMAIL_PATTERN.match(email):
        errors["email"] = "Enter a valid email address."
        return None
    return email


def validate_registration(data):
    errors = {}

    name = _required_string(data, "name", errors)
    if name is not None:
        name = " ".join(name.split())  # trim and collapse inner whitespace
        if not NAME_MIN <= len(name) <= NAME_MAX:
            errors["name"] = f"Name must be between {NAME_MIN} and {NAME_MAX} characters."

    email = _validate_email(data, errors)

    password = _required_string(data, "password", errors)
    if password is not None:
        if not PASSWORD_MIN <= len(password) <= PASSWORD_MAX:
            errors["password"] = (
                f"Password must be between {PASSWORD_MIN} and {PASSWORD_MAX} characters."
            )
        elif not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
            errors["password"] = "Password must contain at least one letter and one number."

    if errors:
        raise ValidationError(errors)
    return {"name": name, "email": email, "password": password}


def validate_login(data):
    errors = {}
    email = _required_string(data, "email", errors)
    password = _required_string(data, "password", errors)
    if password is not None and len(password) > PASSWORD_MAX:
        errors["password"] = "Invalid password."
    if errors:
        raise ValidationError(errors)
    return {"email": normalize_email(email), "password": password}


def _clean_name(data, field, errors, max_length):
    value = _required_string(data, field, errors)
    if value is None:
        return None
    value = " ".join(value.split())
    if len(value) > max_length:
        errors[field] = f"Must be at most {max_length} characters."
        return None
    return value


def parse_money(value, field, errors, *, allow_zero=True):
    """Parse a money value into Decimal with 2 decimal places. Never uses float arithmetic."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        errors[field] = "Must be a number."
        return None
    try:
        # str() first so a JSON float like 1500000.5 becomes Decimal("1500000.5"), not a binary float.
        amount = Decimal(str(value).strip())
    except InvalidOperation:
        errors[field] = "Must be a number."
        return None
    if not amount.is_finite():
        errors[field] = "Must be a number."
    elif amount.as_tuple().exponent < -2:
        errors[field] = "Must have at most 2 decimal places."
    elif amount < 0 or (amount == 0 and not allow_zero):
        errors[field] = "Must be greater than zero." if not allow_zero else "Must not be negative."
    elif amount >= MONEY_MAX:
        errors[field] = "Amount is too large."
    if field in errors:
        return None
    return amount.quantize(Decimal("0.01"))


def _choice(data, field, choices, errors):
    value = _required_string(data, field, errors)
    if value is None:
        return None
    value = value.strip().lower()
    if value not in choices:
        errors[field] = f"Must be one of: {', '.join(choices)}."
        return None
    return value


def validate_account(data, partial=False):
    """Create: account_name and account_type required. Update (partial=True): send only what changes."""
    errors, clean = {}, {}

    if not partial or "account_name" in data:
        clean["account_name"] = _clean_name(data, "account_name", errors, 100)
    if not partial or "account_type" in data:
        clean["account_type"] = _choice(data, "account_type", ACCOUNT_TYPES, errors)
    if "opening_balance" in data:
        clean["opening_balance"] = parse_money(data["opening_balance"], "opening_balance", errors)
    elif not partial:
        clean["opening_balance"] = Decimal("0.00")

    if partial and not clean and not errors:
        errors["body"] = "Send at least one of: account_name, account_type, opening_balance."
    if errors:
        raise ValidationError(errors)
    return clean


def validate_category(data):
    errors = {}
    name = _clean_name(data, "name", errors, 50)
    category_type = _choice(data, "type", CATEGORY_TYPES, errors)
    if errors:
        raise ValidationError(errors)
    return {"name": name, "type": category_type}


DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MONTH_PATTERN = re.compile(r"^\d{4}-\d{2}$")
DESCRIPTION_MAX = 255


def parse_date(value, field, errors):
    """Strict YYYY-MM-DD."""
    if not isinstance(value, str) or not DATE_PATTERN.match(value.strip()):
        errors[field] = "Must be a date in YYYY-MM-DD format."
        return None
    try:
        parsed = date.fromisoformat(value.strip())
    except ValueError:
        errors[field] = "Must be a valid calendar date."
        return None
    if not 2000 <= parsed.year <= 2100:
        errors[field] = "Year must be between 2000 and 2100."
        return None
    return parsed


def parse_month(value, field, errors):
    """Strict YYYY-MM. Returns (first_day, first_day_of_next_month)."""
    if not isinstance(value, str) or not MONTH_PATTERN.match(value.strip()):
        errors[field] = "Must be a month in YYYY-MM format."
        return None
    year, month = (int(part) for part in value.strip().split("-"))
    if not (2000 <= year <= 2100 and 1 <= month <= 12):
        errors[field] = "Must be a valid month."
        return None
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def parse_positive_int(value, field, errors):
    """For IDs in JSON bodies and query strings."""
    if isinstance(value, bool):
        errors[field] = "Must be a positive integer."
        return None
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    if not isinstance(value, int) or value < 1:
        errors[field] = "Must be a positive integer."
        return None
    return value


def validate_transaction(data, partial=False):
    """Checks shape/format only. Ownership and category-type match are checked in the route."""
    errors, clean = {}, {}

    if not partial or "type" in data:
        clean["type"] = _choice(data, "type", CATEGORY_TYPES, errors)
    if not partial or "amount" in data:
        if data.get("amount") is None:
            errors["amount"] = "This field is required."
        else:
            clean["amount"] = parse_money(data["amount"], "amount", errors, allow_zero=False)
    for field in ("account_id", "category_id"):
        if not partial or field in data:
            if data.get(field) is None:
                errors[field] = "This field is required."
            else:
                clean[field] = parse_positive_int(data[field], field, errors)
    if not partial or "transaction_date" in data:
        if data.get("transaction_date") is None:
            errors["transaction_date"] = "This field is required."
        else:
            clean["transaction_date"] = parse_date(data["transaction_date"], "transaction_date", errors)
    if "description" in data:
        description = data["description"]
        if description is None:
            clean["description"] = None
        elif not isinstance(description, str):
            errors["description"] = "Must be a string."
        else:
            description = " ".join(description.split())
            if len(description) > DESCRIPTION_MAX:
                errors["description"] = f"Must be at most {DESCRIPTION_MAX} characters."
            else:
                clean["description"] = description or None

    if partial and not clean and not errors:
        errors["body"] = "Send at least one field to update."
    if errors:
        raise ValidationError(errors)
    return clean


TEMPLATE_PATTERN = re.compile(r"^[a-z0-9_]{1,30}$")
HUNDRED = Decimal("100.00")


def validate_budget_plan(data):
    """Shape and arithmetic checks. Category ownership/type is checked in the route.
    Errors use dotted keys such as "buckets.1.percentage" so the UI can point at the exact field."""
    errors = {}

    template = data.get("template", "custom")
    if not isinstance(template, str) or not TEMPLATE_PATTERN.match(template):
        errors["template"] = "Must be a short identifier like 50_30_20 or custom."

    monthly_income = None
    if data.get("monthly_income") not in (None, ""):
        monthly_income = parse_money(data["monthly_income"], "monthly_income", errors, allow_zero=False)

    raw_buckets = data.get("buckets")
    buckets = []
    if not isinstance(raw_buckets, list) or not raw_buckets:
        errors["buckets"] = "Add at least one bucket."
        raw_buckets = []
    elif len(raw_buckets) > BUDGET_MAX_BUCKETS:
        errors["buckets"] = f"Use at most {BUDGET_MAX_BUCKETS} buckets."
        raw_buckets = []

    seen_names, seen_categories = set(), set()
    for index, raw in enumerate(raw_buckets):
        prefix = f"buckets.{index}"
        if not isinstance(raw, dict):
            errors[prefix] = "Must be an object."
            continue
        bucket_errors = {}
        name = _clean_name(raw, "name", bucket_errors, 50)
        kind = _choice(raw, "kind", BUDGET_BUCKET_KINDS, bucket_errors)
        percentage = None
        if raw.get("percentage") is None:
            bucket_errors["percentage"] = "This field is required."
        else:
            percentage = parse_money(raw["percentage"], "percentage", bucket_errors, allow_zero=False)
            if percentage is not None and percentage > HUNDRED:
                bucket_errors["percentage"] = "Must be at most 100."
                percentage = None

        category_ids = raw.get("category_ids", [])
        if not isinstance(category_ids, list) or any(
            isinstance(c, bool) or not isinstance(c, int) or c < 1 for c in category_ids
        ):
            bucket_errors["category_ids"] = "Must be a list of category IDs."
            category_ids = []
        elif kind == "save" and category_ids:
            bucket_errors["category_ids"] = "Savings buckets don't track spending categories."
        else:
            duplicates = [c for c in category_ids if c in seen_categories]
            if duplicates or len(set(category_ids)) != len(category_ids):
                bucket_errors["category_ids"] = "A category can only belong to one bucket."
            seen_categories.update(category_ids)

        if name and name.lower() in seen_names:
            bucket_errors["name"] = "Bucket names must be different."
        if name:
            seen_names.add(name.lower())

        for field, message in bucket_errors.items():
            errors[f"{prefix}.{field}"] = message
        buckets.append(
            {"name": name, "kind": kind, "percentage": percentage, "category_ids": list(dict.fromkeys(category_ids))}
        )

    if buckets and not any(key.startswith("buckets.") for key in errors):
        total = sum((b["percentage"] for b in buckets), Decimal("0"))
        if total != HUNDRED:
            errors["buckets"] = f"Percentages must add up to 100 (now {total})."

    if errors:
        raise ValidationError(errors)
    return {"template": template, "monthly_income": monthly_income, "buckets": buckets}
