from flask import Blueprint, render_template

main = Blueprint("main", __name__)


@main.route("/")
def home():
    # the home page everyone sees first
    return render_template("home.html")
