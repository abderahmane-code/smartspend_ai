from flask import Blueprint


users_bp = Blueprint("users", __name__, url_prefix="/users")


@users_bp.route("/test")
def test_users():
    return {"module": "users", "status": "ok"}
