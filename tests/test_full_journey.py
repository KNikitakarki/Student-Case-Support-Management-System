from app.extensions import db
from app.models import AuditLog, Case, User

AMY = "amy.student@example.com"
SAM = "sam.staff@example.com"
ADMIN = "admin@example.com"
REQUEST = {"category": "Academic",
           "description": "My laptop broke and I lost my essay the day before the deadline."}
QUESTION = "Can you send the email from your tutor?"
REPLY = "I have forwarded the email from my tutor."
NOTE = "Checked with the tutor by phone."


def get_case(app, case_id):
    with app.app_context():
        return db.session.get(Case, case_id)


def user_id(app, email):
    with app.app_context():
        return User.query.filter_by(email=email).first().id


def case_actions(app, case_id):
    # what happened to one case, oldest first
    with app.app_context():
        return [entry.action for entry in
                AuditLog.query.filter_by(case_id=case_id).order_by(AuditLog.id)]


def test_a_request_goes_all_the_way_from_student_to_archive(app, client, demo, login):
    # 1. the student sends a request
    login(AMY)
    client.post("/student/new", data=REQUEST)
    with app.app_context():
        case_id = Case.query.order_by(Case.id.desc()).first().id
    assert get_case(app, case_id).status == "New"
    client.post("/logout")

    # 2. the admin gives it to a staff member
    login(ADMIN)
    client.post(f"/admin/cases/{case_id}/assign", data={"staff_id": user_id(app, SAM)})
    assert get_case(app, case_id).assigned_staff_id == user_id(app, SAM)
    client.post("/logout")

    # 3. the staff member reads it, starts work, adds a note and asks a question
    login(SAM)
    assert b"My laptop broke" in client.get(f"/staff/cases/{case_id}").data
    client.post(f"/staff/cases/{case_id}/status",
                data={"status": "In Progress", "priority": "Normal"})
    client.post(f"/staff/cases/{case_id}/note", data={"note": NOTE})
    client.post(f"/staff/cases/{case_id}/message", data={"text": QUESTION})
    client.post(f"/staff/cases/{case_id}/status",
                data={"status": "Awaiting Student", "priority": "Normal"})
    assert get_case(app, case_id).status == "Awaiting Student"
    client.post("/logout")

    # 4. the student sees the question, but not the note, and replies
    login(AMY)
    page = client.get(f"/student/cases/{case_id}").data
    assert QUESTION.encode() in page
    assert NOTE.encode() not in page
    client.post(f"/student/cases/{case_id}/reply", data={"text": REPLY})
    assert get_case(app, case_id).status == "In Progress"
    client.post("/logout")

    # 5. the staff member reads the reply and closes the case
    login(SAM)
    assert REPLY.encode() in client.get(f"/staff/cases/{case_id}").data
    client.post(f"/staff/cases/{case_id}/status",
                data={"status": "Closed", "priority": "Normal"})
    assert get_case(app, case_id).status == "Closed"
    client.post("/logout")

    # 6. the admin archives it, and it leaves the lists
    login(ADMIN)
    client.post(f"/admin/cases/{case_id}/archive")
    assert get_case(app, case_id).archived
    assert f"/admin/cases/{case_id}/".encode() not in client.get("/admin/cases").data
    client.post("/logout")
    login(AMY)
    assert f"/student/cases/{case_id}".encode() not in client.get("/student/").data

    # every step is in the audit log, in order
    assert case_actions(app, case_id) == [
        "case created", "case assigned",
        "case viewed", "case updated", "staff note added", "staff message", "case updated",
        "student replied",
        "case viewed", "case updated",
        "case archived",
    ]
