from datetime import timedelta

from flask import Blueprint, flash, redirect, render_template, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.audit import log_action
from app.extensions import db, limiter
from app.forms import LoginForm
from app.models import User, now
from app.security import check_password

auth = Blueprint("auth", __name__)

MAX_FAILED_LOGINS = 5
LOCK_MINUTES = 15

# the same message for every failed login, so it doesn't reveal which emails exist
LOGIN_FAILED = "Wrong email or password. After 5 wrong tries, an account is locked for 15 minutes."


@auth.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        locked = user is not None and user.locked_until is not None and user.locked_until > now()

        if user and not locked and user.is_active and check_password(user.password_hash, form.password.data):
            user.failed_logins = 0
            user.locked_until = None
            db.session.commit()
            # start a fresh session for the logged-in user
            session.clear()
            login_user(user)
            # the session ends after 30 minutes without activity
            session.permanent = True
            log_action("login", user_id=user.id)
            return redirect(url_for("main.home"))

        if user and not locked:
            record_failed_login(user)
        log_action("login failed", user_id=user.id if user else None,
                   details="account locked" if locked else None)
        flash(LOGIN_FAILED)

    return render_template("auth/login.html", form=form)


def record_failed_login(user):
    """Count a wrong password, and lock the account after too many."""
    user.failed_logins += 1
    if user.failed_logins >= MAX_FAILED_LOGINS:
        user.failed_logins = 0
        user.locked_until = now() + timedelta(minutes=LOCK_MINUTES)
        log_action("account locked", user_id=user.id)
    db.session.commit()


@auth.route("/logout", methods=["POST"])
@login_required
def logout():
    # record the logout, end the session, then go back to the login page
    log_action("logout", user_id=current_user.id)
    logout_user()
    flash("You have logged out.")
    return redirect(url_for("auth.login"))
