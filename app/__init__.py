import os

from flask import Flask

from app.config import configs
from app.extensions import csrf, db, limiter, login_manager


def create_app(config_name=None):
    """Create the Flask app and connect all its parts."""
    config_name = config_name or os.environ.get("APP_CONFIG", "development")

    app = Flask(__name__)
    app.config.from_object(configs[config_name])

    # the app must not run without its secret keys
    if not app.testing:
        for key in ("SECRET_KEY", "FERNET_KEY"):
            if not app.config.get(key):
                raise RuntimeError(f"{key} is missing. Add it to the .env file.")

    # the database files live in the instance folder
    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)

    # every form must carry a CSRF token
    csrf.init_app(app)
    limiter.init_app(app)

    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to see that page."
    # log the user out if their session cookie turns up on a different browser
    login_manager.session_protection = "strong"

    @login_manager.user_loader
    def load_user(user_id):
        from app.models import User
        return db.session.get(User, int(user_id))

    from app.main import main
    app.register_blueprint(main)

    from app.auth import auth
    app.register_blueprint(auth)

    from app.commands import register_commands
    register_commands(app)

    return app
