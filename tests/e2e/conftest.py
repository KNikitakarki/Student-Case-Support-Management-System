import threading

import pytest
from werkzeug.serving import make_server

from app import create_app
from app.extensions import db, limiter


@pytest.fixture
def server():
    """Run the app with the demo data on a real local web server, for the browser tests."""
    app = create_app("testing")
    # a real browser sends the CSRF token, so check it just like the live app does
    app.config["WTF_CSRF_ENABLED"] = True
    with app.app_context():
        limiter.reset()
        db.create_all()
    app.test_cli_runner().invoke(args=["seed-demo"])

    # port 0 lets the computer pick any free port
    web_server = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=web_server.serve_forever)
    thread.start()

    yield f"http://127.0.0.1:{web_server.server_port}"

    web_server.shutdown()
    thread.join()
    with app.app_context():
        db.session.remove()
        db.drop_all()
