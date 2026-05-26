from datetime import date
from decimal import Decimal

from sqlalchemy import func

from app.ai_engine.waste_detector import detect_financial_waste
from app.budgets.models import Budget
from app.extensions import db
from app.finance.models import Category, Expense, Income


def get_user_dashboard_summary(user_id, today=None):
    today = today or date.today()
    start_date = date(today.year, today.month, 1)
    if today.month == 12:
        end_date = date(today.year + 1, 1, 1)
    else:
        end_date = date(today.year, today.month + 1, 1)

    income_records = (
        Income.query.filter(
            Income.user_id == user_id,
            Income.date >= start_date,
            Income.date < end_date,
        )
        .order_by(Income.date.desc(), Income.id.desc())
        .all()
    )
    expense_records = (
        Expense.query.filter(
            Expense.user_id == user_id,
            Expense.date >= start_date,
            Expense.date < end_date,
        )
        .order_by(Expense.date.desc(), Expense.id.desc())
        .all()
    )

    total_income = sum((record.amount for record in income_records), Decimal("0"))
    total_expenses = sum((record.amount for record in expense_records), Decimal("0"))
    remaining_balance = total_income - total_expenses
    savings_rate = calculate_percentage(remaining_balance, total_income)

    total_budget = (
        db.session.query(func.coalesce(func.sum(Budget.monthly_limit), 0))
        .filter(
            Budget.user_id == user_id,
            Budget.month == today.month,
            Budget.year == today.year,
        )
        .scalar()
    )
    total_budget = Decimal(total_budget or 0)
    budget_used_percentage = calculate_percentage(total_expenses, total_budget)

    top_categories = get_top_spending_categories(user_id, start_date, end_date)
    waste_analysis = detect_financial_waste(user_id, today=today)

    return {
        "period": {"month": today.month, "year": today.year},
        "total_income": total_income,
        "total_expenses": total_expenses,
        "remaining_balance": remaining_balance,
        "savings_rate": savings_rate,
        "expense_count": len(expense_records),
        "income_count": len(income_records),
        "total_budget": total_budget,
        "has_budget": total_budget > 0,
        "budget_used_percentage": budget_used_percentage,
        "top_categories": top_categories,
        "recent_expenses": expense_records[:5],
        "recent_income": income_records[:5],
        "financial_status": get_financial_status(total_income, total_expenses),
        "expense_chart": {
            "labels": [item["name"] for item in top_categories],
            "values": [float(item["total"]) for item in top_categories],
        },
        "income_expense_chart": {
            "labels": ["Income", "Expenses"],
            "values": [float(total_income), float(total_expenses)],
        },
        "waste_analysis": waste_analysis,
    }


def calculate_percentage(part, whole):
    if not whole:
        return Decimal("0")
    return (part / whole * Decimal("100")).quantize(Decimal("0.01"))


def get_financial_status(total_income, total_expenses):
    if total_income == 0 and total_expenses == 0:
        return "No data"
    if total_expenses > total_income:
        return "Critical"
    if total_expenses > total_income * Decimal("0.70"):
        return "Warning"
    return "Good"


def get_top_spending_categories(user_id, start_date, end_date):
    rows = (
        db.session.query(Category.name, func.sum(Expense.amount))
        .join(Expense, Expense.category_id == Category.id)
        .filter(
            Expense.user_id == user_id,
            Category.user_id == user_id,
            Expense.date >= start_date,
            Expense.date < end_date,
        )
        .group_by(Category.id, Category.name)
        .order_by(func.sum(Expense.amount).desc())
        .limit(5)
        .all()
    )

    return [
        {"name": name, "total": Decimal(total or 0)}
        for name, total in rows
    ]
