from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user

from app.audit import log_action
from app.case_rules import get_case_or_404
from app.extensions import db
from app.forms import CaseForm
from app.models import Case, User
from app.security import role_required

student = Blueprint("student", __name__, url_prefix="/student")


@student.route("/")
@role_required("student")
def dashboard():
    # the student's own requests, newest first
    cases = (Case.query.filter_by(student_id=current_user.id, archived=False)
             .order_by(Case.created_at.desc()).all())
    return render_template("student/dashboard.html", cases=cases)


@student.route("/new", methods=["GET", "POST"])
@role_required("student")
def new_case():
    form = CaseForm()
    if form.validate_on_submit():
        case = Case(student_id=current_user.id, category=form.category.data,
                    priority="Urgent" if form.urgent.data else "Normal")
        case.set_description(form.description.data)
        db.session.add(case)
        db.session.commit()
        log_action("case created", user_id=current_user.id, case_id=case.id)
        flash("Your request has been sent.")
        return redirect(url_for("student.view_case", case_id=case.id))
    return render_template("student/new_case.html", form=form)


@student.route("/cases/<int:case_id>")
@role_required("student")
def view_case(case_id):
    case = get_case_or_404(case_id, current_user)
    staff = db.session.get(User, case.assigned_staff_id) if case.assigned_staff_id else None
    # names of everyone who wrote a message on this case
    author_ids = {message.author_id for message in case.messages}
    names = {user.id: user.full_name for user in User.query.filter(User.id.in_(author_ids))}
    return render_template("student/case.html", case=case, staff=staff, names=names)
