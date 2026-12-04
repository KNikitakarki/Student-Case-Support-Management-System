from flask import Blueprint, render_template

from app.security import role_required

staff = Blueprint("staff", __name__, url_prefix="/staff")


@staff.route("/")
@role_required("staff")
def dashboard():
    # the staff's home page
    return render_template("staff/dashboard.html")
