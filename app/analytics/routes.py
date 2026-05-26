from flask import Blueprint, render_template
from flask_login import current_user, login_required

from app.analytics.services import get_user_dashboard_summary


analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.route("/analytics/test")
def test_analytics():
    return {"module": "analytics", "status": "ok"}


@analytics_bp.route("/dashboard")
@login_required
def dashboard():
    summary = get_user_dashboard_summary(current_user.id)
    return render_template("analytics/dashboard.html", summary=summary)
