from flask import Blueprint, render_template, request
from flask_login import current_user

from app.audit import log_action
from app.case_rules import get_case_or_404
from app.extensions import db
from app.models import STATUSES, Case, User
from app.security import role_required

staff = Blueprint("staff", __name__, url_prefix="/staff")


def names_of(user_ids):
    """Full names for a set of user ids (users live in the other database)."""
    return {user.id: user.full_name for user in User.query.filter(User.id.in_(user_ids))}


@staff.route("/")
@role_required("staff")
def dashboard():
    # only the cases assigned to this staff member
    query = Case.query.filter_by(assigned_staff_id=current_user.id, archived=False)
    # the filter only accepts the fixed status names
    status = request.args.get("status", "")
    if status in STATUSES:
        query = query.filter_by(status=status)
    else:
        status = ""
    # "Urgent" sorts after "Normal", so descending puts urgent cases first, then the oldest
    cases = query.order_by(Case.priority.desc(), Case.created_at).all()
    students = names_of({case.student_id for case in cases})
    return render_template("staff/dashboard.html", cases=cases, students=students,
                           statuses=STATUSES, status=status)


@staff.route("/cases/<int:case_id>")
@role_required("staff")
def view_case(case_id):
    # staff can only open the cases assigned to them
    case = get_case_or_404(case_id, current_user)
    # every staff view of a case is recorded
    log_action("case viewed", user_id=current_user.id, case_id=case.id)
    student = db.session.get(User, case.student_id)
    authors = {item.author_id for item in case.messages + case.staff_notes}
    return render_template("staff/case.html", case=case, student=student, names=names_of(authors))
