from flask import abort

from app.extensions import db
from app.models import Case

# the only status changes allowed (see the status diagram in the design document)
ALLOWED_MOVES = {
    "New": ["In Progress"],
    "In Progress": ["Awaiting Student", "Closed"],
    "Awaiting Student": ["In Progress", "Closed"],
    "Closed": ["In Progress"],
}


def can_see_case(user, case):
    """True if this user may read the case's text and messages."""
    if user.role == "student":
        return case.student_id == user.id
    if user.role == "staff":
        return case.assigned_staff_id == user.id
    # admins only see basic case details, never the text
    return False


def get_case_or_404(case_id, user):
    """Load a case the user is allowed to see, or show "not found"."""
    case = db.session.get(Case, case_id)
    # other people's cases also get "not found", so we don't reveal they exist
    if case is None or not can_see_case(user, case):
        abort(404)
    return case


def can_move(old_status, new_status):
    """True if a case may go from one status to the other."""
    return new_status in ALLOWED_MOVES.get(old_status, [])
