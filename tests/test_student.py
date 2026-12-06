from app.extensions import db
from app.models import AuditLog, Case

AMY = "amy.student@example.com"
BEN = "ben.student@example.com"
SAM = "sam.staff@example.com"
REQUEST = {"category": "Wellbeing", "description": "I feel very anxious about my exams this term."}


def case_id(app, category):
    # each demo case has its own category
    with app.app_context():
        return Case.query.filter_by(category=category).first().id


def get_case(app, category):
    with app.app_context():
        return Case.query.filter_by(category=category).first()


def audit_actions(app):
    with app.app_context():
        return [entry.action for entry in AuditLog.query.order_by(AuditLog.id)]


def test_student_sees_only_their_own_requests(client, demo, login):
    page = login(AMY).data
    assert b"Wellbeing" in page
    assert b"Disability" not in page


def test_new_request_starts_as_new(client, demo, login):
    login(BEN)
    page = client.post("/student/new", data=REQUEST, follow_redirects=True).data
    assert b"Your request has been sent" in page
    assert b"New" in page


def test_new_request_is_stored_encrypted(app, client, demo, login):
    login(BEN)
    client.post("/student/new", data=REQUEST)
    with app.app_context():
        case = Case.query.order_by(Case.id.desc()).first()
        assert case.description != REQUEST["description"]
        assert case.get_description() == REQUEST["description"]


def test_new_request_is_audited(app, client, demo, login):
    login(BEN)
    client.post("/student/new", data=REQUEST)
    assert audit_actions(app)[-1] == "case created"


def test_made_up_category_is_refused(app, client, demo, login):
    login(BEN)
    client.post("/student/new", data={**REQUEST, "category": "Hacking"})
    with app.app_context():
        assert Case.query.filter_by(category="Hacking").count() == 0


def test_short_description_is_refused(app, client, demo, login):
    login(BEN)
    client.post("/student/new", data={**REQUEST, "description": "Help"})
    with app.app_context():
        assert Case.query.count() == 6


def test_script_in_a_request_is_shown_as_text(client, demo, login):
    login(BEN)
    text = "<script>alert('hi')</script> please help me with my rent"
    page = client.post("/student/new", data={**REQUEST, "description": text},
                       follow_redirects=True).data
    assert b"<script>alert" not in page
    assert b"&lt;script&gt;" in page


def test_student_cannot_open_another_students_case(app, client, demo, login):
    login(AMY)
    assert client.get(f"/student/cases/{case_id(app, 'Disability')}").status_code == 404


def test_student_cannot_change_another_students_case(app, client, demo, login):
    login(AMY)
    ben_case = case_id(app, "Disability")
    assert client.post(f"/student/cases/{ben_case}/edit", data=REQUEST).status_code == 404
    assert client.post(f"/student/cases/{ben_case}/withdraw").status_code == 404
    assert client.post(f"/student/cases/{ben_case}/reply", data={"text": "hi"}).status_code == 404


def test_missing_case_gives_not_found(client, demo, login):
    login(AMY)
    assert client.get("/student/cases/999").status_code == 404


def test_staff_notes_never_show_on_student_pages(app, client, demo, login):
    login(BEN)
    page = client.get(f"/student/cases/{case_id(app, 'Academic')}").data
    assert b"GP letter seen" not in page


def test_staff_cannot_open_student_pages(client, demo, login):
    login(SAM)
    assert client.get("/student/").status_code == 403


def test_edit_page_shows_the_saved_request(app, client, demo, login):
    login(AMY)
    page = client.get(f"/student/cases/{case_id(app, 'Wellbeing')}/edit").data
    assert b"stressed about my exams" in page


def test_student_can_edit_a_new_request(app, client, demo, login):
    login(AMY)
    wellbeing = case_id(app, "Wellbeing")
    client.post(f"/student/cases/{wellbeing}/edit", data={**REQUEST, "category": "Academic"})
    with app.app_context():
        assert db.session.get(Case, wellbeing).get_description() == REQUEST["description"]
    assert audit_actions(app)[-1] == "case edited"


def test_edit_is_blocked_after_new(app, client, demo, login):
    login(AMY)
    financial = get_case(app, "Financial")
    page = client.post(f"/student/cases/{financial.id}/edit", data=REQUEST,
                       follow_redirects=True).data
    assert b"only change a request while it is New" in page
    assert get_case(app, "Financial").description == financial.description


def test_edit_and_withdraw_links_are_gone_after_new(app, client, demo, login):
    login(AMY)
    page = client.get(f"/student/cases/{case_id(app, 'Financial')}").data
    assert b"Withdraw" not in page
    assert b"Edit" not in page


def test_withdraw_asks_for_confirmation_first(app, client, demo, login):
    login(AMY)
    page = client.get(f"/student/cases/{case_id(app, 'Wellbeing')}/withdraw").data
    assert b"Are you sure?" in page
    assert get_case(app, "Wellbeing") is not None


def test_withdraw_deletes_the_request_but_keeps_the_audit_entry(app, client, demo, login):
    login(AMY)
    wellbeing = case_id(app, "Wellbeing")
    client.post(f"/student/cases/{wellbeing}/withdraw")
    assert get_case(app, "Wellbeing") is None
    with app.app_context():
        entry = AuditLog.query.filter_by(action="case withdrawn").first()
        assert entry.case_id == wellbeing


def test_withdraw_is_blocked_after_new(app, client, demo, login):
    login(AMY)
    client.post(f"/student/cases/{case_id(app, 'Financial')}/withdraw")
    assert get_case(app, "Financial") is not None


def test_reply_goes_back_to_staff(app, client, demo, login):
    login(BEN)
    disability = case_id(app, "Disability")
    client.post(f"/student/cases/{disability}/reply", data={"text": "My letter is attached."})
    case = get_case(app, "Disability")
    assert case.status == "In Progress"
    assert audit_actions(app)[-1] == "student replied"


def test_reply_is_stored_encrypted(app, client, demo, login):
    login(BEN)
    client.post(f"/student/cases/{case_id(app, 'Disability')}/reply",
                data={"text": "My letter is attached."})
    with app.app_context():
        reply = Case.query.filter_by(category="Disability").first().messages[-1]
        assert reply.text != "My letter is attached."
        assert reply.get_text() == "My letter is attached."


def test_reply_is_blocked_unless_staff_asked(app, client, demo, login):
    login(BEN)
    client.post(f"/student/cases/{case_id(app, 'Academic')}/reply", data={"text": "Hello?"})
    with app.app_context():
        assert Case.query.filter_by(category="Academic").first().messages == []
