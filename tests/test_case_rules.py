from types import SimpleNamespace

import pytest

from app.case_rules import can_move, can_see_case

ALLOWED = [
    ("New", "In Progress"),
    ("In Progress", "Awaiting Student"),
    ("In Progress", "Closed"),
    ("Awaiting Student", "In Progress"),
    ("Awaiting Student", "Closed"),
    ("Closed", "In Progress"),
]

BLOCKED = [
    ("New", "Awaiting Student"),
    ("New", "Closed"),
    ("In Progress", "New"),
    ("Awaiting Student", "New"),
    ("Closed", "New"),
    ("Closed", "Awaiting Student"),
]


@pytest.mark.parametrize("old, new", ALLOWED)
def test_allowed_status_change(old, new):
    assert can_move(old, new)


@pytest.mark.parametrize("old, new", BLOCKED)
def test_blocked_status_change(old, new):
    assert not can_move(old, new)


def test_unknown_status_is_blocked():
    assert not can_move("New", "Deleted")


def user(user_id, role):
    return SimpleNamespace(id=user_id, role=role)


def case(student_id, staff_id=None):
    return SimpleNamespace(student_id=student_id, assigned_staff_id=staff_id)


def test_student_can_see_own_case():
    assert can_see_case(user(1, "student"), case(student_id=1))


def test_student_cannot_see_other_students_case():
    assert not can_see_case(user(1, "student"), case(student_id=2))


def test_staff_can_see_assigned_case():
    assert can_see_case(user(5, "staff"), case(student_id=1, staff_id=5))


def test_staff_cannot_see_unassigned_case():
    assert not can_see_case(user(5, "staff"), case(student_id=1, staff_id=6))


def test_admin_never_sees_case_text():
    assert not can_see_case(user(9, "admin"), case(student_id=1, staff_id=5))
