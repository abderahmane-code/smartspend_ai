from flask import Flask, render_template
from flask.cli import with_appcontext
from flask_login import login_required

from app.admin.routes import admin_bp
from app.analytics.routes import analytics_bp
from app.api.v1.routes import api_v1_bp
from app.auth.routes import auth_bp
from app.business.routes import business_bp
from app.budgets.routes import budgets_bp
from app.config import Config
from app.extensions import db, init_extensions
from app.finance.routes import finance_bp
from app.ministry.routes import ministry_bp
from app.organizations.routes import organizations_bp
from app.reports.routes import reports_bp
from app.users.routes import users_bp


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    init_extensions(app)
    register_blueprints(app)
    register_error_handlers(app)
    register_cli_commands(app)

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/profile")
    @login_required
    def profile():
        return render_template("auth/profile.html")

    return app


def register_blueprints(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(organizations_bp)
    app.register_blueprint(finance_bp)
    app.register_blueprint(budgets_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(api_v1_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(business_bp)
    app.register_blueprint(ministry_bp)


def register_error_handlers(app):
    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403


def register_cli_commands(app):
    @app.cli.command("init-db")
    @with_appcontext
    def init_db():
        from app.users.models import User

        db.create_all()
        print("Database tables created.")
