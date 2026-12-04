import pytest

from app import create_app
from app.commands import DEMO_PASSWORD
from app.extensions import db, limiter


@pytest.fixture
def app():
    # a fresh app with empty test databases
    app = create_app("testing")
    with app.app_context():
        limiter.reset()
        db.create_all()

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    # lets a test send requests to the app
    return app.test_client()


@pytest.fixture
def demo(app):
    # the demo users and cases from "flask seed-demo"
    app.test_cli_runner().invoke(args=["seed-demo"])


@pytest.fixture
def login(client):
    # log in through the real login form
    def do_login(email, password=DEMO_PASSWORD):
        return client.post("/login", data={"email": email, "password": password},
                           follow_redirects=True)
    return do_login
