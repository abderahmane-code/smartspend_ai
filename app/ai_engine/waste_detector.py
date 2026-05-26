from datetime import date
from decimal import Decimal

from sqlalchemy import func

from app.ai_engine.recommender import build_smart_recommendations
from app.ai_engine.rules import (
    detect_budget_overspending,
    detect_category_overspending,
    detect_low_savings_rate,
    detect_overspending_vs_income,
    detect_recurring_expense_risk,
)
from app.ai_engine.scoring import calculate_waste_score, get_risk_level
from app.budgets.models import Budget
from app.extensions import db
from app.finance.models import Category, Expense, Income


def detect_financial_waste(user_id, today=None):
    today = today or date.today()
    start_date = date(today.year, today.month, 1)
    end_date = get_next_month_start(today)

    total_income = get_monthly_income(user_id, start_date, end_date)
    total_expenses = get_monthly_expenses(user_id, start_date, end_date)
    total_budget = get_monthly_budget(user_id, today.month, today.year)

    if total_income == 0 and total_expenses == 0:
        return build_result(
            waste_score=0,
            risk_level="low",
            problems=[],
            recommendations=build_smart_recommendations([], has_no_data=True),
            estimated_savings=0,
            today=today,
        )

    recurring_total, recurring_count = get_recurring_expenses(user_id, start_date, end_date)
    category_summaries = get_category_summaries(user_id, start_date, end_date, today.month, today.year)

    problems = []
    problems.extend(detect_overspending_vs_income(total_income, total_expenses))
    problems.extend(detect_budget_overspending(total_budget, total_expenses))
    problems.extend(detect_category_overspending(category_summaries, total_expenses))
    problems.extend(detect_recurring_expense_risk(recurring_total, recurring_count, total_income))
    problems.extend(detect_low_savings_rate(total_income, total_expenses))

    waste_score = calculate_waste_score(problems)
    risk_level = get_risk_level(waste_score)
    estimated_savings = sum((problem["estimated_savings"] for problem in problems), Decimal("0"))

    return build_result(
        waste_score=waste_score,
        risk_level=risk_level,
        problems=problems,
        recommendations=build_smart_recommendations(problems),
        estimated_savings=estimated_savings,
        today=today,
    )


def build_result(waste_score, risk_level, problems, recommendations, estimated_savings, today):
    return {
        "waste_score": waste_score,
        "risk_level": risk_level,
        "detected_problems": problems,
        "smart_recommendations": recommendations,
        "estimated_monthly_savings": Decimal(estimated_savings).quantize(Decimal("0.01")),
        "analysis_period": {
            "month": today.month,
            "year": today.year,
        },
    }


def get_next_month_start(today):
    if today.month == 12:
        return date(today.year + 1, 1, 1)
    return date(today.year, today.month + 1, 1)


def get_monthly_income(user_id, start_date, end_date):
    total = (
        db.session.query(func.coalesce(func.sum(Income.amount), 0))
        .filter(Income.user_id == user_id, Income.date >= start_date, Income.date < end_date)
        .scalar()
    )
    return Decimal(total or 0)


def get_monthly_expenses(user_id, start_date, end_date):
    total = (
        db.session.query(func.coalesce(func.sum(Expense.amount), 0))
        .filter(Expense.user_id == user_id, Expense.date >= start_date, Expense.date < end_date)
        .scalar()
    )
    return Decimal(total or 0)


def get_monthly_budget(user_id, month, year):
    total = (
        db.session.query(func.coalesce(func.sum(Budget.monthly_limit), 0))
        .filter(Budget.user_id == user_id, Budget.month == month, Budget.year == year)
        .scalar()
    )
    return Decimal(total or 0)


def get_recurring_expenses(user_id, start_date, end_date):
    recurring = (
        db.session.query(func.coalesce(func.sum(Expense.amount), 0), func.count(Expense.id))
        .filter(
            Expense.user_id == user_id,
            Expense.date >= start_date,
            Expense.date < end_date,
            Expense.is_recurring.is_(True),
        )
        .one()
    )
    return Decimal(recurring[0] or 0), recurring[1]


def get_category_summaries(user_id, start_date, end_date, month, year):
    spending_rows = (
        db.session.query(Category.id, Category.name, func.coalesce(func.sum(Expense.amount), 0))
        .join(Expense, Expense.category_id == Category.id)
        .filter(
            Category.user_id == user_id,
            Expense.user_id == user_id,
            Expense.date >= start_date,
            Expense.date < end_date,
        )
        .group_by(Category.id, Category.name)
        .all()
    )

    budget_rows = (
        db.session.query(Budget.category_id, func.coalesce(func.sum(Budget.monthly_limit), 0))
        .filter(Budget.user_id == user_id, Budget.month == month, Budget.year == year)
        .group_by(Budget.category_id)
        .all()
    )
    budgets_by_category = {category_id: Decimal(total or 0) for category_id, total in budget_rows}

    return [
        {
            "category_id": category_id,
            "name": name,
            "spent": Decimal(spent or 0),
            "budget": budgets_by_category.get(category_id, Decimal("0")),
        }
        for category_id, name, spent in spending_rows
    ]
