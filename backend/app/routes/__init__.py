"""Blueprint registration. All API routes live under the /api prefix."""


def register_blueprints(app):
    from .accounts import accounts_bp
    from .auth import auth_bp
    from .budget import budget_bp
    from .categories import categories_bp
    from .dashboard import dashboard_bp
    from .health import health_bp
    from .transactions import transactions_bp

    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(accounts_bp, url_prefix="/api/accounts")
    app.register_blueprint(categories_bp, url_prefix="/api/categories")
    app.register_blueprint(transactions_bp, url_prefix="/api/transactions")
    app.register_blueprint(dashboard_bp, url_prefix="/api/dashboard")
    app.register_blueprint(budget_bp, url_prefix="/api/budget")
