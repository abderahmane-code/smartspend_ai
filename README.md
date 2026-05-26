# SmartSpend AI

SmartSpend AI is the initial Flask monolith foundation for a financial waste reduction platform.

This scaffold includes only the application structure, simple blueprint test routes, a home page, static assets, and a basic test suite.

## Setup

Create and activate a virtual environment:

```bash
python -m venv venv
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Optional: copy `.env.example` to `.env` and adjust values for local development.

## Run

```bash
python run.py
```

Open:

```text
http://127.0.0.1:5000
```

## Test

```bash
pytest
```

## Initialize Database

```bash
python -m flask --app run.py init-db
```

After model changes during local development, delete the local SQLite database and run the command again.

## Create First Super Admin

You can register the first administrator through the web form by selecting the `super_admin` role:

```text
http://127.0.0.1:5000/auth/register
```

## Current Scope

- Flask application factory pattern.
- Simple blueprints for core modules.
- Basic home page.
- Minimal CSS and JavaScript.
- Authentication and role-based access control.
- User, category, income, expense, and budget database models.
- Basic current-month financial dashboard.
- Explainable rule-based financial waste detection engine.
