from flask import Blueprint, render_template

from app.security import role_required

admin = Blueprint("admin", __name__, url_prefix="/admin")


@admin.route("/")
@role_required("admin")
def dashboard():
    # the admin's home page
    return render_template("admin/dashboard.html")
