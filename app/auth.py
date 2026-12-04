from flask import Blueprint, flash, redirect, render_template, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.audit import log_action
from app.forms import LoginForm
from app.models import User
from app.security import check_password

auth = Blueprint("auth", __name__)

# the same message for every failed login, so it doesn't reveal which emails exist
LOGIN_FAILED = "Wrong email or password."


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()

        if user and user.is_active and check_password(user.password_hash, form.password.data):
            # start a fresh session for the logged-in user
            session.clear()
            login_user(user)
            log_action("login", user_id=user.id)
            return redirect(url_for("main.home"))

        log_action("login failed", user_id=user.id if user else None)
        flash(LOGIN_FAILED)

    return render_template("auth/login.html", form=form)


@auth.route("/logout", methods=["POST"])
@login_required
def logout():
    log_action("logout", user_id=current_user.id)
    logout_user()
    flash("You have logged out.")
    return redirect(url_for("auth.login"))
