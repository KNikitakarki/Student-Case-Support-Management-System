import os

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


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret-key"
    FERNET_KEY = Fernet.generate_key().decode()
    # in-memory databases, emptied after every test
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SQLALCHEMY_BINDS = {"users": "sqlite://"}


class ProductionConfig(Config):
    DEBUG = False


configs = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
