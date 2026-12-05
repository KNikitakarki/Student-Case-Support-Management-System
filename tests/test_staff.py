from app.extensions import db
from app.models import AuditLog, Case

SAM = "sam.staff@example.com"
PRIYA = "priya.staff@example.com"
BEN = "ben.student@example.com"
AMY = "amy.student@example.com"


def case_id(app, category):
    # each demo case has its own category
    with app.app_context():
        return Case.query.filter_by(category=category).first().id


def get_case(app, category):
    with app.app_context():
        return Case.query.filter_by(category=category).first()


def last_audit(app):
    with app.app_context():
        return AuditLog.query.order_by(AuditLog.id.desc()).first()


def link_to(app, category):
    return f"/staff/cases/{case_id(app, category)}".encode()


def test_staff_see_only_their_assigned_cases(app, client, demo, login):
    page = login(SAM).data
    assert link_to(app, "Disability") in page
    assert link_to(app, "Academic") in page
    # assigned to Priya, and not assigned yet
    assert link_to(app, "Financial") not in page
    assert link_to(app, "Wellbeing") not in page


def test_status_filter_shows_only_that_status(client, demo, login):
    login(SAM)
    page = client.get("/staff/?status=Awaiting Student").data
    assert b"Disability" in page
    assert b"Academic" not in page


def test_made_up_status_filter_is_ignored(client, demo, login):
    login(SAM)
    page = client.get("/staff/?status=<script>").data
    assert b"Disability" in page
    assert b"<script>" not in page


def test_staff_cannot_open_a_case_not_assigned_to_them(app, client, demo, login):
    login(SAM)
    assert client.get(f"/staff/cases/{case_id(app, 'Financial')}").status_code == 404


def test_staff_case_page_shows_request_messages_and_notes(app, client, demo, login):
    login(SAM)
    page = client.get(f"/staff/cases/{case_id(app, 'Academic')}").data
    assert b"I missed two weeks of lectures" in page
    assert b"GP letter seen" in page


def test_staff_case_view_is_logged(app, client, demo, login):
    login(SAM)
    academic = case_id(app, "Academic")
    client.get(f"/staff/cases/{academic}")
    entry = last_audit(app)
    assert entry.action == "case viewed"
    assert entry.case_id == academic


def test_allowed_status_change_is_saved_and_logged(app, client, demo, login):
    login(SAM)
    academic = case_id(app, "Academic")
    client.post(f"/staff/cases/{academic}/status",
                data={"status": "Awaiting Student", "priority": "Normal"})
    assert get_case(app, "Academic").status == "Awaiting Student"
    assert last_audit(app).details == "status In Progress to Awaiting Student"


def test_blocked_status_change_is_refused(app, client, demo, login):
    login(PRIYA)
    page = client.post(f"/staff/cases/{case_id(app, 'Accommodation')}/status",
                       data={"status": "Awaiting Student", "priority": "Normal"},
                       follow_redirects=True).data
    assert b"go from Closed to Awaiting Student" in page
    assert get_case(app, "Accommodation").status == "Closed"


def test_made_up_status_is_refused(app, client, demo, login):
    login(SAM)
    client.post(f"/staff/cases/{case_id(app, 'Academic')}/status",
                data={"status": "Deleted", "priority": "Normal"})
    assert get_case(app, "Academic").status == "In Progress"


def test_priority_change_is_saved_and_logged(app, client, demo, login):
    login(SAM)
    client.post(f"/staff/cases/{case_id(app, 'Academic')}/status",
                data={"status": "In Progress", "priority": "Urgent"})
    assert get_case(app, "Academic").priority == "Urgent"
    assert last_audit(app).details == "priority Normal to Urgent"


def test_staff_message_is_shown_to_the_student(app, client, demo, login):
    login(SAM)
    academic = case_id(app, "Academic")
    client.post(f"/staff/cases/{academic}/message", data={"text": "Please send your GP letter."})
    assert last_audit(app).action == "staff message"
    client.post("/logout")
    login(BEN)
    assert b"Please send your GP letter." in client.get(f"/student/cases/{academic}").data


def test_staff_note_is_stored_encrypted(app, client, demo, login):
    login(SAM)
    client.post(f"/staff/cases/{case_id(app, 'Academic')}/note", data={"note": "Phoned Ben."})
    with app.app_context():
        note = Case.query.filter_by(category="Academic").first().staff_notes[-1]
        assert note.text != "Phoned Ben."
        assert note.get_text() == "Phoned Ben."
    assert last_audit(app).action == "staff note added"


def test_new_staff_note_is_hidden_from_the_student(app, client, demo, login):
    login(SAM)
    academic = case_id(app, "Academic")
    client.post(f"/staff/cases/{academic}/note", data={"note": "Phoned Ben."})
    client.post("/logout")
    login(BEN)
    assert b"Phoned Ben." not in client.get(f"/student/cases/{academic}").data


def test_staff_cannot_change_a_case_not_assigned_to_them(app, client, demo, login):
    login(SAM)
    financial = case_id(app, "Financial")
    status = {"status": "Closed", "priority": "Normal"}
    assert client.post(f"/staff/cases/{financial}/status", data=status).status_code == 404
    assert client.post(f"/staff/cases/{financial}/message", data={"text": "hi"}).status_code == 404
    assert client.post(f"/staff/cases/{financial}/note", data={"note": "hi"}).status_code == 404


def test_archived_case_cannot_be_changed(app, client, demo, login):
    with app.app_context():
        case = Case.query.filter_by(category="Accommodation").first()
        case.archived = True
        db.session.commit()
    login(PRIYA)
    response = client.post(f"/staff/cases/{case_id(app, 'Accommodation')}/note", data={"note": "hi"})
    assert response.status_code == 403


def test_students_cannot_use_staff_pages(app, client, demo, login):
    login(AMY)
    assert client.get("/staff/").status_code == 403
    assert client.post(f"/staff/cases/{case_id(app, 'Wellbeing')}/note",
                       data={"note": "hi"}).status_code == 403
