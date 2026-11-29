"""Input validation helpers. Each validator returns clean data or raises ValidationError."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from flask import request
from werkzeug.exceptions import BadRequest

from ..constants import ACCOUNT_TYPES, CATEGORY_TYPES, MONEY_MAX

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
