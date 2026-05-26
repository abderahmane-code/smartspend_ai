import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///smartspend_ai.db",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
