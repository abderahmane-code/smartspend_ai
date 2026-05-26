from flask import Blueprint


api_v1_bp = Blueprint("api_v1", __name__, url_prefix="/api/v1")


@api_v1_bp.route("/test")
def test_api_v1():
    return {"module": "api_v1", "status": "ok"}
