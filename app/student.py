from collections import Counter

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.audit import log_action
from app.case_rules import get_case_or_404
from app.extensions import db
from app.forms import CaseForm, MessageForm
from app.models import STATUSES, Case, Message, User
from app.security import role_required

student = Blueprint("student", __name__, url_prefix="/student")


@student.route("/")
@role_required("student")
def dashboard():
    # the student's own requests, newest first
    cases = (Case.query.filter_by(student_id=current_user.id, archived=False)
             .order_by(Case.created_at.desc()).all())
    # how many requests have each status
    counts = Counter(case.status for case in cases)
    return render_template("student/dashboard.html", cases=cases, counts=counts, statuses=STATUSES)


@student.route("/new", methods=["GET", "POST"])
@role_required("student")
def new_case():
    # send a new request; the text is encrypted and the action is logged
    form = CaseForm()
    if form.validate_on_submit():
        case = Case(student_id=current_user.id, category=form.category.data,
                    priority="Urgent" if form.urgent.data else "Normal")
        case.set_description(form.description.data)
        db.session.add(case)
        db.session.commit()
        log_action("case created", user_id=current_user.id, case_id=case.id)
        flash("Your request has been sent.", "success")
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
    return render_template("student/case.html", case=case, staff=staff, names=names,
                           form=MessageForm())


@student.route("/cases/<int:case_id>/reply", methods=["POST"])
@role_required("student")
def reply(case_id):
    case = get_case_or_404(case_id, current_user)
    # students reply only when staff have asked them for something
    if case.status != "Awaiting Student":
        flash("You can reply when staff ask you for more information.", "error")
        return redirect(url_for("student.view_case", case_id=case.id))

    form = MessageForm()
    if form.validate_on_submit():
        message = Message(author_id=current_user.id)
        message.set_text(form.text.data)
        case.messages.append(message)
        # the case goes back to staff automatically
        case.status = "In Progress"
        db.session.commit()
        log_action("student replied", user_id=current_user.id, case_id=case.id)
        flash("Your reply has been sent.", "success")
    else:
        flash("Please write a reply of up to 2,000 characters.", "error")
    return redirect(url_for("student.view_case", case_id=case.id))


def still_new(case):
    """Students can only change a request while it is New."""
    if case.status == "New":
        return True
    flash("You can only change a request while it is New.", "error")
    return False


@student.route("/cases/<int:case_id>/edit", methods=["GET", "POST"])
@role_required("student")
def edit_case(case_id):
    case = get_case_or_404(case_id, current_user)
    if not still_new(case):
        return redirect(url_for("student.view_case", case_id=case.id))

    form = CaseForm()
    if form.validate_on_submit():
        case.category = form.category.data
        case.priority = "Urgent" if form.urgent.data else "Normal"
        case.set_description(form.description.data)
        db.session.commit()
        log_action("case edited", user_id=current_user.id, case_id=case.id)
        flash("Your request has been updated.", "success")
        return redirect(url_for("student.view_case", case_id=case.id))

    # fill the form with the saved request when the page first opens
    if request.method == "GET":
        form.category.data = case.category
        form.description.data = case.get_description()
        form.urgent.data = case.priority == "Urgent"
    return render_template("student/edit_case.html", form=form, case=case)


@student.route("/cases/<int:case_id>/withdraw", methods=["GET", "POST"])
@role_required("student")
def withdraw_case(case_id):
    case = get_case_or_404(case_id, current_user)
    if not still_new(case):
        return redirect(url_for("student.view_case", case_id=case.id))

    # the page asks "are you sure?" first; only the button (a POST) deletes
    if request.method == "POST":
        db.session.delete(case)
        db.session.commit()
        # the audit entry stays after the case is gone
        log_action("case withdrawn", user_id=current_user.id, case_id=case_id)
        flash("Your request has been withdrawn.", "success")
        return redirect(url_for("student.dashboard"))
    return render_template("student/withdraw.html", case=case)
