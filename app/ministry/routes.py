from flask import Blueprint

from app.auth.decorators import role_required


ministry_bp = Blueprint("ministry", __name__, url_prefix="/ministry")


@ministry_bp.route("/test")
@role_required("ministry_user", "ministry_admin")
def test_ministry():
    return {"module": "ministry", "status": "ok"}
