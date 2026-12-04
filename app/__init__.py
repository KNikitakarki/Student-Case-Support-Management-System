import os

from flask import Flask

from app.config import configs
from app.extensions import db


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

    from app.main import main
    app.register_blueprint(main)

    from app.commands import register_commands
    register_commands(app)

    return app
