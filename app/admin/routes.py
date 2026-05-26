from flask import Blueprint

from app.auth.decorators import role_required


admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/test")
@role_required("super_admin")
def test_admin():
    return {"module": "admin", "status": "ok"}
