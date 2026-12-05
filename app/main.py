from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user

main = Blueprint("main", __name__)


@main.route("/")
def home():
    # logged-in users go straight to their own dashboard
    if current_user.is_authenticated:
        return redirect(url_for(f"{current_user.role}.dashboard"))
    return render_template("home.html")


@main.route("/privacy")
def privacy():
    # what we store, why, who can see it and how long we keep it
    return render_template("privacy.html")
