import pytest

from app import create_app


@pytest.fixture
def app():
    # a fresh app with test settings
    return create_app("testing")


@pytest.fixture
def client(app):
    # lets a test send requests to the app
    return app.test_client()
