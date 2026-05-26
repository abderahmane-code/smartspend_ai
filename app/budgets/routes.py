from decimal import Decimal, InvalidOperation

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.budgets.models import Budget
from app.extensions import db
from app.finance.models import Category


budgets_bp = Blueprint("budgets", __name__)


@budgets_bp.route("/budgets/test")
def test_budgets():
    return {"module": "budgets", "status": "ok"}


def parse_positive_amount(value):
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError):
        return None

    if amount <= 0:
        return None
    return amount


def validate_period(month, year):
    try:
        month_value = int(month)
        year_value = int(year)
    except (TypeError, ValueError):
        return None, None

    if not 1 <= month_value <= 12:
        return None, None
    if not 2000 <= year_value <= 2100:
        return None, None
    return month_value, year_value


@budgets_bp.route("/budgets")
@login_required
def budgets():
    budget_records = (
        Budget.query.filter_by(user_id=current_user.id)
        .order_by(Budget.year.desc(), Budget.month.desc())
        .all()
    )
    return render_template("budgets/budgets.html", budgets=budget_records)


@budgets_bp.route("/budgets/add", methods=["GET", "POST"])
@login_required
def add_budget():
    return save_budget()


@budgets_bp.route("/budgets/<int:budget_id>/edit", methods=["GET", "POST"])
@login_required
def edit_budget(budget_id):
    budget = Budget.query.filter_by(id=budget_id, user_id=current_user.id).first_or_404()
    return save_budget(budget)


def save_budget(budget=None):
    categories = (
        Category.query.filter_by(user_id=current_user.id, type="expense")
        .order_by(Category.name.asc())
        .all()
    )

    if request.method == "POST":
        monthly_limit = parse_positive_amount(request.form.get("monthly_limit", ""))
        month, year = validate_period(request.form.get("month"), request.form.get("year"))
        category_id = request.form.get("category_id")
        category = None

        if category_id:
            category = Category.query.filter_by(
                id=category_id,
                user_id=current_user.id,
                type="expense",
            ).first()

        if category is None:
            flash("A valid expense category is required.", "error")
        elif monthly_limit is None:
            flash("Monthly limit must be positive.", "error")
        elif month is None or year is None:
            flash("Month or year is invalid.", "error")
        else:
            if budget is None:
                budget = Budget(user_id=current_user.id)
                db.session.add(budget)

            budget.category_id = category.id
            budget.monthly_limit = monthly_limit
            budget.month = month
            budget.year = year
            db.session.commit()
            flash("Budget saved.", "success")
            return redirect(url_for("budgets.budgets"))

    return render_template(
        "budgets/budget_form.html",
        budget=budget,
        categories=categories,
    )


@budgets_bp.route("/budgets/<int:budget_id>/delete", methods=["POST"])
@login_required
def delete_budget(budget_id):
    budget = Budget.query.filter_by(id=budget_id, user_id=current_user.id).first()
    if budget is None:
        abort(403)

    db.session.delete(budget)
    db.session.commit()
    flash("Budget deleted.", "success")
    return redirect(url_for("budgets.budgets"))
