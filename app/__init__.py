import os

from flask import Flask, render_template
from flask_login import current_user
from werkzeug.middleware.proxy_fix import ProxyFix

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

    # behind nginx, take the visitor's real address from nginx, so login limits count each visitor
    if app.config.get("BEHIND_PROXY"):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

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
        user = db.session.get(User, int(user_id))
        # deactivated users are logged out straight away
        if user is None or not user.is_active:
            return None
        return user

    from app.main import main
    app.register_blueprint(main)

    from app.auth import auth
    app.register_blueprint(auth)

    from app.student import student
    from app.staff import staff
    from app.admin import admin
    app.register_blueprint(student)
    app.register_blueprint(staff)
    app.register_blueprint(admin)

    # friendly error pages that never show internal details
    for code in ERROR_MESSAGES:
        app.register_error_handler(code, show_error)

    @app.after_request
    def add_security_headers(response):
        """Extra browser protections on every page."""
        # only our own files; Bootstrap's small icons are data: images
        response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        # don't let the browser keep copies of private pages
        if current_user.is_authenticated:
            response.headers["Cache-Control"] = "no-store"
        if app.config.get("SESSION_COOKIE_SECURE"):
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response

    from app.commands import register_commands
    register_commands(app)

    return app


ERROR_MESSAGES = {
    400: "Something was wrong with that request. Please go back and try again.",
    403: "You don't have permission to see that page.",
    404: "We couldn't find that page.",
    405: "That action isn't allowed here.",
    413: "That was too much to send in one go.",
    429: "Too many tries. Please wait a minute and try again.",
    500: "Something went wrong on our side. Please try again later.",
}


def show_error(error):
    # show our own error page with a plain message, never the technical details
    code = getattr(error, "code", 500)
    return render_template("errors/error.html", code=code, message=ERROR_MESSAGES[code]), code
