from flask import Blueprint, render_template

from app.security import role_required

student = Blueprint("student", __name__, url_prefix="/student")


@student.route("/")
@role_required("student")
def dashboard():
    # the student's home page
    return render_template("student/dashboard.html")
