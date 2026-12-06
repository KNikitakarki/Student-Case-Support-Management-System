from app.extensions import db
from app.models import AuditLog, Case, User

ADMIN = "admin@example.com"
AMY = "amy.student@example.com"
BEN = "ben.student@example.com"
SAM = "sam.staff@example.com"
NEW_STAFF = {"full_name": "Dan Staff", "email": "dan.staff@example.com", "role": "staff",
             "password": "a-long-first-password"}
CASE_TEXTS = [b"stressed about my exams", b"changing my course", b"student loan",
              b"dyslexia", b"missed two weeks", b"mould"]


def user_id(app, email):
    with app.app_context():
        return User.query.filter_by(email=email).first().id


def get_user(app, email):
    with app.app_context():
        return User.query.filter_by(email=email).first()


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


def test_admin_pages_refuse_students_and_staff(client, demo, login):
    for email in (AMY, SAM):
        login(email)
        for page in ("/admin/users", "/admin/cases", "/admin/audit"):
            assert client.get(page).status_code == 403
        client.post("/logout")


def test_user_list_shows_everyone_but_no_password_hashes(client, demo, login):
    login(ADMIN)
    page = client.get("/admin/users").data
    for name in (b"Alex Admin", b"Sam Wellbeing", b"Priya Finance", b"Amy Student", b"Ben Student"):
        assert name in page
    assert b"$argon2" not in page


def test_admin_can_create_a_user(app, client, demo, login):
    login(ADMIN)
    client.post("/admin/users/new", data=NEW_STAFF)
    dan = get_user(app, NEW_STAFF["email"])
    assert dan.role == "staff"
    assert dan.password_hash != NEW_STAFF["password"]
    assert last_audit(app).action == "user created"


def test_new_user_can_log_in(client, demo, login):
    login(ADMIN)
    client.post("/admin/users/new", data=NEW_STAFF)
    client.post("/logout")
    assert b"Cases assigned to you" in login(NEW_STAFF["email"], NEW_STAFF["password"]).data


def test_short_first_password_is_refused(app, client, demo, login):
    login(ADMIN)
    client.post("/admin/users/new", data={**NEW_STAFF, "password": "short"})
    assert get_user(app, NEW_STAFF["email"]) is None


def test_duplicate_email_is_refused(app, client, demo, login):
    login(ADMIN)
    page = client.post("/admin/users/new", data={**NEW_STAFF, "email": AMY}).data
    assert b"Someone already has this email" in page
    with app.app_context():
        assert User.query.filter_by(email=AMY).count() == 1


def test_deactivated_user_cannot_log_in(app, client, demo, login):
    login(ADMIN)
    client.post(f"/admin/users/{user_id(app, AMY)}/active")
    assert last_audit(app).action == "user deactivated"
    client.post("/logout")
    assert b"Wrong email or password" in login(AMY).data


def test_admin_cannot_deactivate_themselves(app, client, demo, login):
    login(ADMIN)
    client.post(f"/admin/users/{user_id(app, ADMIN)}/active")
    assert get_user(app, ADMIN).is_active


def test_admin_can_change_a_role(app, client, demo, login):
    login(ADMIN)
    client.post(f"/admin/users/{user_id(app, AMY)}/role", data={"role": "staff"})
    assert get_user(app, AMY).role == "staff"
    assert last_audit(app).details.endswith("student to staff")


def test_admin_cannot_change_their_own_role(app, client, demo, login):
    login(ADMIN)
    client.post(f"/admin/users/{user_id(app, ADMIN)}/role", data={"role": "student"})
    assert get_user(app, ADMIN).role == "admin"


def test_made_up_role_is_refused(app, client, demo, login):
    login(ADMIN)
    client.post(f"/admin/users/{user_id(app, AMY)}/role", data={"role": "superuser"})
    assert get_user(app, AMY).role == "student"


def test_admin_pages_never_show_case_text(client, demo, login):
    login(ADMIN)
    for page in ("/admin/", "/admin/cases", "/admin/audit"):
        content = client.get(page).data
        assert not any(text in content for text in CASE_TEXTS)


def test_admin_cannot_open_case_pages(app, client, demo, login):
    login(ADMIN)
    wellbeing = case_id(app, "Wellbeing")
    assert client.get(f"/student/cases/{wellbeing}").status_code == 403
    assert client.get(f"/staff/cases/{wellbeing}").status_code == 403


def test_assigned_case_appears_for_the_staff_member(app, client, demo, login):
    login(ADMIN)
    wellbeing = case_id(app, "Wellbeing")
    client.post(f"/admin/cases/{wellbeing}/assign", data={"staff_id": user_id(app, SAM)})
    assert last_audit(app).action == "case assigned"
    client.post("/logout")
    login(SAM)
    assert client.get(f"/staff/cases/{wellbeing}").status_code == 200


def test_case_can_only_go_to_active_staff(app, client, demo, login):
    login(ADMIN)
    client.post(f"/admin/cases/{case_id(app, 'Wellbeing')}/assign",
                data={"staff_id": user_id(app, AMY)})
    assert get_case(app, "Wellbeing").assigned_staff_id is None


def test_only_closed_cases_can_be_archived(app, client, demo, login):
    login(ADMIN)
    client.post(f"/admin/cases/{case_id(app, 'Wellbeing')}/archive")
    assert not get_case(app, "Wellbeing").archived


def test_archived_case_leaves_every_list(app, client, demo, login):
    mould = case_id(app, "Accommodation")
    login(ADMIN)
    client.post(f"/admin/cases/{mould}/archive")
    assert last_audit(app).action == "case archived"
    assert f"#{mould}<".encode() not in client.get("/admin/cases").data
    client.post("/logout")
    login(BEN)
    assert f"/student/cases/{mould}".encode() not in client.get("/student/").data


def test_audit_log_shows_newest_first(client, demo, login):
    login(AMY)
    client.post("/student/new", data={"category": "Other", "description": "Where is the library?"})
    client.post("/logout")
    login(ADMIN)
    page = client.get("/admin/audit").data
    # Amy logged out after she created the case, so her logout comes higher up the page
    assert page.index(b"<td>logout</td>") < page.index(b"<td>case created</td>")
