"""Category listing and creation. Users see system categories plus their own."""
from flask import Blueprint, request
from flask_jwt_extended import current_user, jwt_required
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from ..constants import CATEGORY_TYPES
from ..extensions import db
from ..models import Category
from ..utils.responses import error_response, success_response
from ..utils.validators import ValidationError, get_json_body, validate_category

categories_bp = Blueprint("categories", __name__)


@categories_bp.get("")
@jwt_required()
def list_categories():
    query = db.select(Category).where(Category.visible_to(current_user.id))

    category_type = request.args.get("type")
    if category_type is not None:
        if category_type not in CATEGORY_TYPES:
            raise ValidationError({"type": f"Must be one of: {', '.join(CATEGORY_TYPES)}."})
        query = query.filter_by(type=category_type)

    categories = db.session.execute(query.order_by(Category.type, Category.name)).scalars()
    return success_response({"categories": [c.to_dict() for c in categories]})


@categories_bp.post("")
@jwt_required()
def create_category():
    payload = validate_category(get_json_body())

    # Block duplicates of the user's own OR a system category with the same type (case-insensitive).
    duplicate = db.session.execute(
        db.select(Category.id).where(
            Category.visible_to(current_user.id),
            Category.type == payload["type"],
            func.lower(Category.name) == payload["name"].lower(),
        )
    ).first()
    if duplicate:
        return _exists_response()

    category = Category(user_id=current_user.id, **payload)
    db.session.add(category)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _exists_response()
    return success_response({"category": category.to_dict()}, "Category created.", 201)


def _exists_response():
    return error_response("CATEGORY_EXISTS", "A category with this name and type already exists.", 409)
