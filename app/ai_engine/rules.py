from decimal import Decimal


def create_problem(code, severity, title, description, recommendation, estimated_savings=0):
    return {
        "code": code,
        "severity": severity,
        "title": title,
        "description": description,
        "recommendation": recommendation,
        "estimated_savings": Decimal(estimated_savings),
    }


def detect_overspending_vs_income(total_income, total_expenses):
    if total_income <= 0:
        if total_expenses > 0:
            return [
                create_problem(
                    "OVERSPENDING_INCOME",
                    "critical",
                    "Expenses exceed recorded income",
                    "This month has expenses but no recorded income, so spending is above available income.",
                    "Add all income sources and reduce non-essential spending until income covers expenses.",
                    total_expenses,
                )
            ]
        return []

    expense_ratio = total_expenses / total_income
    if total_expenses > total_income:
        return [
            create_problem(
                "OVERSPENDING_INCOME",
                "critical",
                "Expenses exceed income",
                f"Monthly expenses are {expense_ratio:.0%} of income, which means spending is above income.",
                "Cut variable expenses immediately and review large purchases or commitments.",
                total_expenses - total_income,
            )
        ]
    if expense_ratio >= Decimal("0.80"):
        return [
            create_problem(
                "HIGH_EXPENSE_RATIO",
                "high",
                "Expenses are close to income",
                f"Monthly expenses are {expense_ratio:.0%} of income, leaving limited financial room.",
                "Review the largest spending categories and set stricter monthly limits.",
                total_expenses * Decimal("0.10"),
            )
        ]
    if expense_ratio >= Decimal("0.70"):
        return [
            create_problem(
                "MEDIUM_EXPENSE_RATIO",
                "medium",
                "Expenses are rising against income",
                f"Monthly expenses are {expense_ratio:.0%} of income, which may limit savings.",
                "Reduce flexible spending before it becomes an overspending pattern.",
                total_expenses * Decimal("0.05"),
            )
        ]
    return []


def detect_budget_overspending(total_budget, total_expenses):
    if total_budget <= 0:
        return [
            create_problem(
                "NO_MONTHLY_BUDGET",
                "low",
                "No monthly budget set",
                "No budget exists for the current month, so budget usage cannot be measured.",
                "Create monthly budgets for expense categories to control spending.",
                0,
            )
        ]

    budget_usage = total_expenses / total_budget
    if total_expenses > total_budget:
        severity = "critical" if budget_usage >= Decimal("1.25") else "high"
        return [
            create_problem(
                "BUDGET_OVERSPENDING",
                severity,
                "Spending exceeds monthly budget",
                f"Current expenses are {budget_usage:.0%} of the monthly budget.",
                "Review categories over budget and lower discretionary spending for the rest of the month.",
                total_expenses - total_budget,
            )
        ]
    if budget_usage > Decimal("0.90"):
        return [
            create_problem(
                "HIGH_BUDGET_USAGE",
                "high" if budget_usage > Decimal("0.97") else "medium",
                "Budget usage is high",
                f"Current expenses have already used {budget_usage:.0%} of the monthly budget.",
                "Slow spending until the next budget period and prioritize necessary expenses only.",
                total_expenses * Decimal("0.05"),
            )
        ]
    return []


def detect_category_overspending(category_summaries, total_expenses):
    problems = []
    for item in category_summaries:
        name = item["name"]
        spent = item["spent"]
        budget = item["budget"]

        if budget > 0 and spent > budget:
            problems.append(
                create_problem(
                    "CATEGORY_BUDGET_OVERSPENDING",
                    "high",
                    f"{name} exceeds its category budget",
                    f"{name} spending is {spent} against a category budget of {budget}.",
                    f"Reduce {name} spending or adjust the category budget if the limit is unrealistic.",
                    spent - budget,
                )
            )

        if total_expenses > 0 and spent / total_expenses > Decimal("0.50"):
            problems.append(
                create_problem(
                    "CATEGORY_CONCENTRATION_RISK",
                    "medium",
                    f"{name} dominates monthly spending",
                    f"{name} represents more than 50% of total expenses this month.",
                    f"Review {name} transactions to confirm the concentration is intentional.",
                    spent * Decimal("0.05"),
                )
            )

    return problems


def detect_recurring_expense_risk(recurring_total, recurring_count, total_income):
    if recurring_count == 0:
        return []
    if total_income <= 0:
        return [
            create_problem(
                "RECURRING_WITHOUT_INCOME",
                "medium",
                "Recurring expenses exist without income",
                "Recurring expenses are recorded this month, but no income is recorded.",
                "Add income records or pause non-essential recurring payments.",
                recurring_total,
            )
        ]
    if recurring_total / total_income > Decimal("0.30"):
        return [
            create_problem(
                "HIGH_RECURRING_EXPENSES",
                "medium",
                "Recurring expenses are high",
                "Recurring expenses represent more than 30% of monthly income.",
                "Audit subscriptions, memberships, and repeated payments for cancellation opportunities.",
                recurring_total * Decimal("0.10"),
            )
        ]
    return []


def detect_low_savings_rate(total_income, total_expenses):
    if total_income <= 0 and total_expenses <= 0:
        return []
    if total_income <= 0:
        return [
            create_problem(
                "NEGATIVE_SAVINGS_RATE",
                "critical",
                "Savings rate is negative",
                "Expenses are recorded while income is zero, creating a negative savings position.",
                "Record income accurately and reduce expenses until spending is below income.",
                total_expenses,
            )
        ]

    savings_rate = (total_income - total_expenses) / total_income
    if savings_rate < 0:
        return [
            create_problem(
                "NEGATIVE_SAVINGS_RATE",
                "critical",
                "Savings rate is negative",
                f"Spending is above income, producing a savings rate of {savings_rate:.0%}.",
                "Reduce expenses below income before adding new discretionary spending.",
                total_expenses - total_income,
            )
        ]
    if savings_rate < Decimal("0.10"):
        return [
            create_problem(
                "LOW_SAVINGS_RATE_HIGH",
                "high",
                "Savings rate is below 10%",
                f"The current savings rate is {savings_rate:.0%}, leaving little financial buffer.",
                "Target at least 10% savings by cutting low-priority spending.",
                total_income * Decimal("0.10") - (total_income - total_expenses),
            )
        ]
    if savings_rate < Decimal("0.20"):
        return [
            create_problem(
                "LOW_SAVINGS_RATE_MEDIUM",
                "medium",
                "Savings rate is below 20%",
                f"The current savings rate is {savings_rate:.0%}.",
                "Increase savings gradually by reducing one or two flexible expense categories.",
                total_income * Decimal("0.20") - (total_income - total_expenses),
            )
        ]
    return []
