from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user

from app.audit import log_action
from app.extensions import db
from app.forms import AssignForm, RoleForm, UserForm
from app.models import ROLES, AuditLog, Case, User
from app.security import hash_password, role_required

admin = Blueprint("admin", __name__, url_prefix="/admin")


@admin.route("/")
@role_required("admin")
def dashboard():
    # simple counts for the admin's home page
    counts = {
        "students": User.query.filter_by(role="student", is_active=True).count(),
        "staff": User.query.filter_by(role="staff", is_active=True).count(),
        "waiting": Case.query.filter_by(archived=False, assigned_staff_id=None).count(),
        "open": Case.query.filter_by(archived=False).filter(Case.status != "Closed").count(),
        "to_archive": Case.query.filter_by(archived=False, status="Closed").count(),
    }
    return render_template("admin/dashboard.html", counts=counts)


@admin.route("/users")
@role_required("admin")
def users():
    # everyone, grouped by role
    people = User.query.order_by(User.role, User.full_name).all()
    return render_template("admin/users.html", users=people, roles=ROLES)


@admin.route("/users/new", methods=["GET", "POST"])
@role_required("admin")
def new_user():
    form = UserForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        # student number and course are kept only for students
        is_student = form.role.data == "student"
        student_number = (form.student_number.data or "").strip() if is_student else ""
        course = (form.course.data or "").strip() if is_student else ""
        if User.query.filter_by(email=email).first():
            form.email.errors.append("Someone already has this email.")
        elif student_number and User.query.filter_by(student_number=student_number).first():
            form.student_number.errors.append("Someone already has this student number.")
        else:
            user = User(full_name=form.full_name.data.strip(), email=email, role=form.role.data,
                        student_number=student_number or None,
                        course=course or None,
                        password_hash=hash_password(form.password.data))
            db.session.add(user)
            db.session.commit()
            log_action("user created", user_id=current_user.id,
                       details=f"{user.full_name} (user {user.id}) as {user.role}")
            flash(f"{user.full_name} can now log in.", "success")
            return redirect(url_for("admin.users"))
    return render_template("admin/new_user.html", form=form)


def get_user_or_404(user_id):
    # find a user by number, or show "not found"
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)
    return user


@admin.route("/users/<int:user_id>/active", methods=["POST"])
@role_required("admin")
def toggle_active(user_id):
    user = get_user_or_404(user_id)
    # admins can't lock themselves out
    if user.id == current_user.id:
        flash("You can't change your own account.", "error")
        return redirect(url_for("admin.users"))

    # users are deactivated, never deleted, so the audit log stays complete
    user.is_active = not user.is_active
    db.session.commit()
    action = "user activated" if user.is_active else "user deactivated"
    log_action(action, user_id=current_user.id, details=f"{user.full_name} (user {user.id})")
    flash(f"{user.full_name}: {action}.", "success")
    return redirect(url_for("admin.users"))


@admin.route("/users/<int:user_id>/role", methods=["POST"])
@role_required("admin")
def change_role(user_id):
    user = get_user_or_404(user_id)
    # admins can't change their own role
    if user.id == current_user.id:
        flash("You can't change your own account.", "error")
        return redirect(url_for("admin.users"))

    form = RoleForm()
    if not form.validate_on_submit():
        flash("Please choose a role from the list.", "error")
    elif form.role.data != user.role:
        old_role = user.role
        user.role = form.role.data
        db.session.commit()
        log_action("role changed", user_id=current_user.id,
                   details=f"{user.full_name} (user {user.id}) {old_role} to {user.role}")
        flash(f"{user.full_name} is now {user.role}.", "success")
    return redirect(url_for("admin.users"))


def active_staff():
    # staff who can be given cases, sorted by name
    return User.query.filter_by(role="staff", is_active=True).order_by(User.full_name).all()


@admin.route("/cases")
@role_required("admin")
def cases():
    # basic details only: admins never see the request text
    waiting = (Case.query.filter_by(archived=False, assigned_staff_id=None)
               .order_by(Case.created_at).all())
    assigned = (Case.query.filter_by(archived=False).filter(Case.assigned_staff_id.isnot(None))
                .order_by(Case.created_at).all())
    staff_ids = {case.assigned_staff_id for case in assigned}
    names = {user.id: user.full_name for user in User.query.filter(User.id.in_(staff_ids))}
    return render_template("admin/cases.html", waiting=waiting, assigned=assigned,
                           staff=active_staff(), names=names)


def get_case_for_admin(case_id):
    # admins load the case only to change who handles it, never to read it
    case = db.session.get(Case, case_id)
    if case is None or case.archived:
        abort(404)
    return case


@admin.route("/cases/<int:case_id>/assign", methods=["POST"])
@role_required("admin")
def assign_case(case_id):
    case = get_case_for_admin(case_id)
    form = AssignForm()
    # only active staff can be chosen, whatever the form sends
    form.staff_id.choices = [(person.id, person.full_name) for person in active_staff()]
    if form.validate_on_submit():
        case.assigned_staff_id = form.staff_id.data
        db.session.commit()
        log_action("case assigned", user_id=current_user.id, case_id=case.id,
                   details=f"to user {form.staff_id.data}")
        flash(f"Case #{case.id} has been assigned.", "success")
    else:
        flash("Please choose a staff member from the list.", "error")
    return redirect(url_for("admin.cases"))


@admin.route("/cases/<int:case_id>/archive", methods=["POST"])
@role_required("admin")
def archive_case(case_id):
    case = get_case_for_admin(case_id)
    # only closed cases can be archived; archived cases are read-only and hidden from lists
    if case.status != "Closed":
        flash("Only closed cases can be archived.", "error")
    else:
        case.archived = True
        db.session.commit()
        log_action("case archived", user_id=current_user.id, case_id=case.id)
        flash(f"Case #{case.id} has been archived.", "success")
    return redirect(url_for("admin.cases"))


@admin.route("/audit")
@role_required("admin")
def audit_log():
    # the latest 200 entries, newest first; this page can only read the log
    entries = AuditLog.query.order_by(AuditLog.id.desc()).limit(200).all()
    user_ids = {entry.user_id for entry in entries}
    names = {user.id: user.full_name for user in User.query.filter(User.id.in_(user_ids))}
    return render_template("admin/audit.html", entries=entries, names=names)
