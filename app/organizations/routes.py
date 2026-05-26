from flask import Blueprint


organizations_bp = Blueprint("organizations", __name__, url_prefix="/organizations")


@organizations_bp.route("/test")
def test_organizations():
    return {"module": "organizations", "status": "ok"}
