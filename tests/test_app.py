from datetime import date

import pytest

from app import create_app
from app.ai_engine.waste_detector import detect_financial_waste
from app.budgets.models import Budget
from app.extensions import db
from app.finance.models import Category, Expense, Income
from app.users.models import User


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = False


@pytest.fixture()
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def create_user(email, role="individual"):
    user = User(full_name="Test User", email=email, role=role)
    user.set_password("secret-password")
    db.session.add(user)
    db.session.commit()
    return user


def login(client, email):
    return client.post(
        "/auth/login",
        data={"email": email, "password": "secret-password"},
        follow_redirects=True,
    )


def test_home_page_loads(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"SmartSpend AI" in response.data


def test_blueprint_test_routes_load(client):
    routes = [
        "/auth/test",
        "/users/test",
        "/organizations/test",
        "/finance/test",
        "/budgets/test",
        "/analytics/test",
        "/reports/test",
        "/api/v1/test",
    ]

    for route in routes:
        response = client.get(route)
        assert response.status_code == 200
        assert response.get_json()["status"] == "ok"


def test_register_page_loads(client):
    response = client.get("/auth/register")

    assert response.status_code == 200
    assert b"Create account" in response.data


def test_login_page_loads(client):
    response = client.get("/auth/login")

    assert response.status_code == 200
    assert b"Login" in response.data


def test_protected_profile_redirects_when_not_logged_in(client):
    response = client.get("/profile")

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_user_password_is_hashed(app):
    with app.app_context():
        user = User(
            full_name="Test User",
            email="test@example.com",
            role="individual",
        )
        user.set_password("secret-password")
        db.session.add(user)
        db.session.commit()

        saved_user = User.query.filter_by(email="test@example.com").first()

        assert saved_user.password_hash != "secret-password"
        assert saved_user.check_password("secret-password")


def test_role_required_blocks_unauthorized_role(client, app):
    with app.app_context():
        create_user("regular@example.com")

    login(client, "regular@example.com")

    response = client.get("/admin/test")

    assert response.status_code == 403
    assert b"Access denied" in response.data


@pytest.mark.parametrize(
    "path",
    [
        "/dashboard",
        "/finance/categories",
        "/finance/income",
        "/finance/expenses",
        "/budgets",
    ],
)
def test_finance_pages_require_login(client, path):
    response = client.get(path)

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_logged_in_user_can_access_categories_page(client, app):
    with app.app_context():
        create_user("owner@example.com")

    login(client, "owner@example.com")
    response = client.get("/finance/categories")

    assert response.status_code == 200
    assert b"Categories" in response.data


def test_category_creation_works(client, app):
    with app.app_context():
        create_user("category@example.com")

    login(client, "category@example.com")
    response = client.post(
        "/finance/categories/add",
        data={"name": "Food", "type": "expense"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Food" in response.data

    with app.app_context():
        category = Category.query.filter_by(name="Food").first()
        assert category is not None
        assert category.type == "expense"


def test_income_positive_amount_validation(client, app):
    with app.app_context():
        create_user("income@example.com")

    login(client, "income@example.com")
    response = client.post(
        "/finance/income/add",
        data={"source": "Salary", "amount": "-10", "date": "2026-05-20"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Income amount must be positive" in response.data

    with app.app_context():
        assert Income.query.count() == 0


def test_expense_positive_amount_validation(client, app):
    with app.app_context():
        user = create_user("expense@example.com")
        category = Category(user_id=user.id, name="Food", type="expense")
        db.session.add(category)
        db.session.commit()
        category_id = category.id

    login(client, "expense@example.com")
    response = client.post(
        "/finance/expenses/add",
        data={
            "title": "Lunch",
            "amount": "0",
            "category_id": category_id,
            "date": "2026-05-20",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Expense amount must be positive" in response.data

    with app.app_context():
        assert Expense.query.count() == 0


def test_user_cannot_delete_another_users_category(client, app):
    with app.app_context():
        owner = create_user("category-owner@example.com")
        create_user("category-attacker@example.com")
        category = Category(user_id=owner.id, name="Private", type="expense")
        db.session.add(category)
        db.session.commit()
        category_id = category.id

    login(client, "category-attacker@example.com")
    response = client.post(f"/finance/categories/{category_id}/delete")

    assert response.status_code == 404

    with app.app_context():
        assert db.session.get(Category, category_id) is not None


def test_user_cannot_delete_another_users_expense(client, app):
    with app.app_context():
        owner = create_user("expense-owner@example.com")
        create_user("expense-attacker@example.com")
        category = Category(user_id=owner.id, name="Travel", type="expense")
        db.session.add(category)
        db.session.flush()
        expense = Expense(
            user_id=owner.id,
            title="Ticket",
            amount=100,
            category_id=category.id,
            date=date(2026, 5, 20),
        )
        db.session.add(expense)
        db.session.commit()
        expense_id = expense.id

    login(client, "expense-attacker@example.com")
    response = client.post(f"/finance/expenses/{expense_id}/delete")

    assert response.status_code == 403

    with app.app_context():
        assert db.session.get(Expense, expense_id) is not None


def test_logged_in_user_can_access_dashboard(client, app):
    with app.app_context():
        create_user("dashboard@example.com")

    login(client, "dashboard@example.com")
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert b"Financial dashboard" in response.data


def test_dashboard_works_with_no_financial_data(client, app):
    with app.app_context():
        create_user("empty-dashboard@example.com")

    login(client, "empty-dashboard@example.com")
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert b"No data" in response.data
    assert b"No monthly budget exists" in response.data


def test_dashboard_calculates_income_and_expenses_correctly(client, app):
    today = date.today()
    with app.app_context():
        user = create_user("summary@example.com")
        category = Category(user_id=user.id, name="Food", type="expense")
        db.session.add(category)
        db.session.flush()
        db.session.add(
            Income(
                user_id=user.id,
                source="Salary",
                amount=1000,
                date=today,
            )
        )
        db.session.add(
            Expense(
                user_id=user.id,
                title="Groceries",
                amount=250,
                category_id=category.id,
                date=today,
            )
        )
        db.session.add(
            Budget(
                user_id=user.id,
                category_id=category.id,
                monthly_limit=500,
                month=today.month,
                year=today.year,
            )
        )
        db.session.commit()

    login(client, "summary@example.com")
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert b"1000.00" in response.data
    assert b"250.00" in response.data
    assert b"750.00" in response.data
    assert b"75.00%" in response.data
    assert b"50.00%" in response.data
    assert b"Good" in response.data


def test_dashboard_does_not_show_another_users_data(client, app):
    today = date.today()
    with app.app_context():
        owner = create_user("dashboard-owner@example.com")
        viewer = create_user("dashboard-viewer@example.com")
        category = Category(user_id=owner.id, name="Secret Category", type="expense")
        db.session.add(category)
        db.session.flush()
        db.session.add(
            Income(
                user_id=owner.id,
                source="Secret Income",
                amount=9999,
                date=today,
            )
        )
        db.session.add(
            Expense(
                user_id=owner.id,
                title="Secret Expense",
                amount=888,
                category_id=category.id,
                date=today,
            )
        )
        db.session.add(
            Category(user_id=viewer.id, name="Viewer Category", type="expense")
        )
        db.session.commit()

    login(client, "dashboard-viewer@example.com")
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert b"Secret Income" not in response.data
    assert b"Secret Expense" not in response.data
    assert b"Secret Category" not in response.data
    assert b"9999.00" not in response.data


def test_waste_detector_returns_no_data_result(app):
    today = date.today()
    with app.app_context():
        user = create_user("waste-empty@example.com")
        result = detect_financial_waste(user.id, today=today)

    assert result["waste_score"] == 0
    assert result["risk_level"] == "low"
    assert result["detected_problems"] == []
    assert "Start by adding" in result["smart_recommendations"][0]
    assert result["analysis_period"] == {"month": today.month, "year": today.year}


def test_waste_detector_overspending_produces_critical_risk(app):
    today = date.today()
    with app.app_context():
        user = create_user("waste-critical@example.com")
        category = Category(user_id=user.id, name="General", type="expense")
        db.session.add(category)
        db.session.flush()
        db.session.add(Income(user_id=user.id, source="Salary", amount=500, date=today))
        db.session.add(
            Expense(
                user_id=user.id,
                title="Large purchase",
                amount=900,
                category_id=category.id,
                date=today,
            )
        )
        db.session.commit()

        result = detect_financial_waste(user.id, today=today)

    assert result["risk_level"] == "critical"
    assert result["waste_score"] == 100
    assert any(problem["code"] == "OVERSPENDING_INCOME" for problem in result["detected_problems"])


def test_waste_detector_budget_overspending_is_detected(app):
    today = date.today()
    with app.app_context():
        user = create_user("waste-budget@example.com")
        category = Category(user_id=user.id, name="Food", type="expense")
        db.session.add(category)
        db.session.flush()
        db.session.add(Income(user_id=user.id, source="Salary", amount=2000, date=today))
        db.session.add(
            Expense(
                user_id=user.id,
                title="Groceries",
                amount=650,
                category_id=category.id,
                date=today,
            )
        )
        db.session.add(
            Budget(
                user_id=user.id,
                category_id=category.id,
                monthly_limit=500,
                month=today.month,
                year=today.year,
            )
        )
        db.session.commit()

        result = detect_financial_waste(user.id, today=today)

    codes = [problem["code"] for problem in result["detected_problems"]]
    assert "BUDGET_OVERSPENDING" in codes
    assert "CATEGORY_BUDGET_OVERSPENDING" in codes


def test_waste_detector_low_savings_rate_is_detected(app):
    today = date.today()
    with app.app_context():
        user = create_user("waste-savings@example.com")
        category = Category(user_id=user.id, name="Shopping", type="expense")
        db.session.add(category)
        db.session.flush()
        db.session.add(Income(user_id=user.id, source="Salary", amount=1000, date=today))
        db.session.add(
            Expense(
                user_id=user.id,
                title="Shopping",
                amount=850,
                category_id=category.id,
                date=today,
            )
        )
        db.session.commit()

        result = detect_financial_waste(user.id, today=today)

    assert any(
        problem["code"] == "LOW_SAVINGS_RATE_MEDIUM"
        for problem in result["detected_problems"]
    )


def test_dashboard_displays_waste_score(client, app):
    with app.app_context():
        create_user("dashboard-waste@example.com")

    login(client, "dashboard-waste@example.com")
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert b"Waste score" in response.data
    assert b"0/100" in response.data
