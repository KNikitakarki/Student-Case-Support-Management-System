import os
import secrets
from datetime import timedelta

from cryptography.fernet import Fernet
from dotenv import load_dotenv

# load settings from the .env file
load_dotenv()


class Config:
    """Settings shared by every environment."""
    SECRET_KEY = os.environ.get("SECRET_KEY")
    FERNET_KEY = os.environ.get("FERNET_KEY")

    # two separate databases: cases (the default) and users
    SQLALCHEMY_DATABASE_URI = os.environ.get("CASES_DATABASE_URL", "sqlite:///cases.db")
    SQLALCHEMY_BINDS = {"users": os.environ.get("USERS_DATABASE_URL", "sqlite:///users.db")}

    # session cookie: hidden from JavaScript, not sent by other websites, gone after 30 idle minutes
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)

    # refuse requests bigger than 64 KB
    MAX_CONTENT_LENGTH = 64 * 1024

    # demo accounts share a known password, so they are only allowed where a setting says so
    ALLOW_DEMO_DATA = False


class DevelopmentConfig(Config):
    """Settings for trying the app on your own computer."""
    DEBUG = True
    ALLOW_DEMO_DATA = True


class TestingConfig(Config):
    """Settings for the automated tests."""
    TESTING = True
    ALLOW_DEMO_DATA = True
    # new random keys every time the tests run
    SECRET_KEY = secrets.token_hex(32)
    FERNET_KEY = Fernet.generate_key().decode()
    # tests post forms directly; one test switches this back on to check CSRF
    WTF_CSRF_ENABLED = False
    # in-memory databases, emptied after every test
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SQLALCHEMY_BINDS = {"users": "sqlite://"}


class ProductionConfig(Config):
    """Settings for the live server."""
    DEBUG = False
    # only send the session cookie over HTTPS
    SESSION_COOKIE_SECURE = True
    # the live app runs behind nginx (see the deployment guide)
    BEHIND_PROXY = True


configs = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
