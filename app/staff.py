from collections import Counter

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.audit import log_action
from app.case_rules import ALLOWED_MOVES, can_move, get_case_or_404
from app.extensions import db
from app.forms import MessageForm, NoteForm, StatusForm
from app.models import STATUSES, Case, Message, StaffNote, User
from app.security import role_required

staff = Blueprint("staff", __name__, url_prefix="/staff")


def names_of(user_ids):
    """Full names for a set of user ids (users live in the other database)."""
    return {user.id: user.full_name for user in User.query.filter(User.id.in_(user_ids))}


@staff.route("/")
@role_required("staff")
def dashboard():
    # only the cases assigned to this staff member
    # ("Urgent" sorts after "Normal", so descending puts urgent cases first, then the oldest)
    cases = (Case.query.filter_by(assigned_staff_id=current_user.id, archived=False)
             .order_by(Case.priority.desc(), Case.created_at).all())
    # how many cases have each status, and how many are urgent
    counts = Counter(case.status for case in cases)
    urgent = sum(1 for case in cases if case.priority == "Urgent")
    # the filter only accepts the fixed status names
    status = request.args.get("status", "")
    if status in STATUSES:
        cases = [case for case in cases if case.status == status]
    else:
        status = ""
    students = names_of({case.student_id for case in cases})
    return render_template("staff/dashboard.html", cases=cases, students=students, counts=counts,
                           urgent=urgent, statuses=STATUSES, status=status)


@staff.route("/cases/<int:case_id>")
@role_required("staff")
def view_case(case_id):
    # staff can only open the cases assigned to them
    case = get_case_or_404(case_id, current_user)
    # every staff view of a case is recorded
    log_action("case viewed", user_id=current_user.id, case_id=case.id)
    student = db.session.get(User, case.student_id)
    authors = {item.author_id for item in case.messages + case.staff_notes}
    return render_template("staff/case.html", case=case, student=student, names=names_of(authors),
                           next_statuses=ALLOWED_MOVES[case.status],
                           status_form=StatusForm(obj=case), message_form=MessageForm(),
                           note_form=NoteForm())


def get_open_case(case_id):
    """An assigned case that can still be changed."""
    case = get_case_or_404(case_id, current_user)
    # archived cases are read-only
    if case.archived:
        abort(403)
    return case


def back_to(case):
    # go back to the case page after a change
    return redirect(url_for("staff.view_case", case_id=case.id))


@staff.route("/cases/<int:case_id>/status", methods=["POST"])
@role_required("staff")
def change_status(case_id):
    case = get_open_case(case_id)
    form = StatusForm()
    if not form.validate_on_submit():
        flash("Please choose a status and a priority from the lists.", "error")
        return back_to(case)

    new_status, new_priority = form.status.data, form.priority.data
    # status changes must follow the fixed rules
    if new_status != case.status and not can_move(case.status, new_status):
        flash(f"A case can't go from {case.status} to {new_status}.", "error")
        return back_to(case)

    changes = []
    if new_status != case.status:
        changes.append(f"status {case.status} to {new_status}")
        case.status = new_status
    if new_priority != case.priority:
        changes.append(f"priority {case.priority} to {new_priority}")
        case.priority = new_priority
    if changes:
        db.session.commit()
        log_action("case updated", user_id=current_user.id, case_id=case.id,
                   details="; ".join(changes))
        flash("The case has been updated.", "success")
    return back_to(case)


@staff.route("/cases/<int:case_id>/message", methods=["POST"])
@role_required("staff")
def send_message(case_id):
    # send a message to the student; it is encrypted and logged
    case = get_open_case(case_id)
    form = MessageForm()
    if form.validate_on_submit():
        message = Message(author_id=current_user.id)
        message.set_text(form.text.data)
        case.messages.append(message)
        db.session.commit()
        log_action("staff message", user_id=current_user.id, case_id=case.id)
        flash("Your message has been sent to the student.", "success")
    else:
        flash("Please write a message of up to 2,000 characters.", "error")
    return back_to(case)


@staff.route("/cases/<int:case_id>/note", methods=["POST"])
@role_required("staff")
def add_note(case_id):
    # add a private note that students never see; it is encrypted and logged
    case = get_open_case(case_id)
    form = NoteForm()
    if form.validate_on_submit():
        note = StaffNote(author_id=current_user.id)
        note.set_text(form.note.data)
        case.staff_notes.append(note)
        db.session.commit()
        log_action("staff note added", user_id=current_user.id, case_id=case.id)
        flash("Your note has been saved.", "success")
    else:
        flash("Please write a note of up to 2,000 characters.", "error")
    return back_to(case)
