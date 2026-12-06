import pytest
from cryptography.fernet import Fernet
from werkzeug.middleware.proxy_fix import ProxyFix

from app import create_app
from app.config import ProductionConfig


@pytest.fixture
def production_keys(monkeypatch):
    # made-up keys, so these tests don't need a .env file
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", "made-up-secret-key-for-a-test")
    monkeypatch.setattr(ProductionConfig, "FERNET_KEY", Fernet.generate_key().decode())


@pytest.mark.parametrize("key", ["SECRET_KEY", "FERNET_KEY"])
def test_app_will_not_start_without_its_keys(monkeypatch, production_keys, key):
    monkeypatch.setattr(ProductionConfig, key, None)
    with pytest.raises(RuntimeError, match=key):
        create_app("production")


def test_production_turns_debug_and_demo_data_off(production_keys):
    app = create_app("production")
    assert not app.debug
    assert not app.config["ALLOW_DEMO_DATA"]


def test_production_only_works_over_https(production_keys):
    app = create_app("production")
    assert app.config["SESSION_COOKIE_SECURE"]
    response = app.test_client().get("/")
    assert response.headers["Strict-Transport-Security"] == "max-age=31536000"


def test_production_reads_the_visitors_address_from_nginx(production_keys):
    app = create_app("production")
    assert isinstance(app.wsgi_app, ProxyFix)


def test_too_big_request_is_refused(client):
    response = client.post("/login", data={"email": "amy.student@example.com",
                                           "password": "x" * 70_000})
    assert response.status_code == 413
    assert b"too much to send" in response.data
