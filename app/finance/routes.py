from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.finance.models import Category, Expense, Income


finance_bp = Blueprint("finance", __name__, url_prefix="/finance")


@finance_bp.route("/test")
def test_finance():
    return {"module": "finance", "status": "ok"}


def parse_positive_amount(value):
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError):
        return None

    if amount <= 0:
        return None
    return amount


def parse_date(value):
    if not value:
        return date.today()
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def get_user_category_or_404(category_id):
    return Category.query.filter_by(id=category_id, user_id=current_user.id).first_or_404()


@finance_bp.route("/categories")
@login_required
def categories():
    user_categories = (
        Category.query.filter_by(user_id=current_user.id)
        .order_by(Category.type.asc(), Category.name.asc())
        .all()
    )
    return render_template("finance/categories.html", categories=user_categories)


@finance_bp.route("/categories/add", methods=["GET", "POST"])
@login_required
def add_category():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category_type = request.form.get("type", "").strip()

        if not name:
            flash("Category name is required.", "error")
        elif category_type not in Category.allowed_types():
            flash("Category type must be expense or income.", "error")
        else:
            category = Category(user_id=current_user.id, name=name, type=category_type)
            db.session.add(category)
            db.session.commit()
            flash("Category created.", "success")
            return redirect(url_for("finance.categories"))

    return render_template("finance/category_form.html", category=None)


@finance_bp.route("/categories/<int:category_id>/delete", methods=["POST"])
@login_required
def delete_category(category_id):
    category = get_user_category_or_404(category_id)
    if category.expenses or category.budgets:
        flash("Category is in use and cannot be deleted.", "error")
        return redirect(url_for("finance.categories"))

    db.session.delete(category)
    db.session.commit()
    flash("Category deleted.", "success")
    return redirect(url_for("finance.categories"))


@finance_bp.route("/income")
@login_required
def income():
    income_records = (
        Income.query.filter_by(user_id=current_user.id)
        .order_by(Income.date.desc(), Income.id.desc())
        .all()
    )
    return render_template("finance/income.html", income_records=income_records)


@finance_bp.route("/income/add", methods=["GET", "POST"])
@login_required
def add_income():
    return save_income()


@finance_bp.route("/income/<int:income_id>/edit", methods=["GET", "POST"])
@login_required
def edit_income(income_id):
    income_record = Income.query.filter_by(id=income_id, user_id=current_user.id).first_or_404()
    return save_income(income_record)


def save_income(income_record=None):
    if request.method == "POST":
        source = request.form.get("source", "").strip()
        amount = parse_positive_amount(request.form.get("amount", ""))
        record_date = parse_date(request.form.get("date", ""))
        note = request.form.get("note", "").strip()

        if not source:
            flash("Income source is required.", "error")
        elif amount is None:
            flash("Income amount must be positive.", "error")
        elif record_date is None:
            flash("Income date is invalid.", "error")
        else:
            if income_record is None:
                income_record = Income(user_id=current_user.id)
                db.session.add(income_record)

            income_record.source = source
            income_record.amount = amount
            income_record.date = record_date
            income_record.note = note
            db.session.commit()
            flash("Income saved.", "success")
            return redirect(url_for("finance.income"))

    return render_template("finance/income_form.html", income_record=income_record)


@finance_bp.route("/income/<int:income_id>/delete", methods=["POST"])
@login_required
def delete_income(income_id):
    income_record = Income.query.filter_by(id=income_id, user_id=current_user.id).first_or_404()
    db.session.delete(income_record)
    db.session.commit()
    flash("Income deleted.", "success")
    return redirect(url_for("finance.income"))


@finance_bp.route("/expenses")
@login_required
def expenses():
    expense_records = (
        Expense.query.filter_by(user_id=current_user.id)
        .order_by(Expense.date.desc(), Expense.id.desc())
        .all()
    )
    return render_template("finance/expenses.html", expenses=expense_records)


@finance_bp.route("/expenses/add", methods=["GET", "POST"])
@login_required
def add_expense():
    return save_expense()


@finance_bp.route("/expenses/<int:expense_id>/edit", methods=["GET", "POST"])
@login_required
def edit_expense(expense_id):
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first_or_404()
    return save_expense(expense)


def save_expense(expense=None):
    categories = (
        Category.query.filter_by(user_id=current_user.id, type="expense")
        .order_by(Category.name.asc())
        .all()
    )

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        amount = parse_positive_amount(request.form.get("amount", ""))
        category_id = request.form.get("category_id")
        payment_method = request.form.get("payment_method", "").strip()
        note = request.form.get("note", "").strip()
        is_recurring = request.form.get("is_recurring") == "on"
        expense_date = parse_date(request.form.get("date", ""))
        category = None

        if category_id:
            category = Category.query.filter_by(
                id=category_id,
                user_id=current_user.id,
                type="expense",
            ).first()

        if not title:
            flash("Expense title is required.", "error")
        elif amount is None:
            flash("Expense amount must be positive.", "error")
        elif expense_date is None:
            flash("Expense date is invalid.", "error")
        elif category is None:
            flash("A valid expense category is required.", "error")
        else:
            if expense is None:
                expense = Expense(user_id=current_user.id)
                db.session.add(expense)

            expense.title = title
            expense.amount = amount
            expense.category_id = category.id
            expense.date = expense_date
            expense.payment_method = payment_method
            expense.note = note
            expense.is_recurring = is_recurring
            db.session.commit()
            flash("Expense saved.", "success")
            return redirect(url_for("finance.expenses"))

    return render_template(
        "finance/expense_form.html",
        expense=expense,
        categories=categories,
    )


@finance_bp.route("/expenses/<int:expense_id>/delete", methods=["POST"])
@login_required
def delete_expense(expense_id):
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first()
    if expense is None:
        abort(403)

    db.session.delete(expense)
    db.session.commit()
    flash("Expense deleted.", "success")
    return redirect(url_for("finance.expenses"))
