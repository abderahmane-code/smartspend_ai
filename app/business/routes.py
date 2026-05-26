from flask import Blueprint

from app.auth.decorators import role_required


business_bp = Blueprint("business", __name__, url_prefix="/business")


@business_bp.route("/test")
@role_required("business_owner", "accountant")
def test_business():
    return {"module": "business", "status": "ok"}
