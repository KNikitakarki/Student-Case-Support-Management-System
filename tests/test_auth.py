from datetime import timedelta

from app.extensions import db
from app.models import AuditLog, User, now

AMY = "amy.student@example.com"
SAM = "sam.staff@example.com"
ADMIN = "admin@example.com"
WRONG = "not the password"


def test_login_page_loads(client):
    assert client.get("/login").status_code == 200


def test_right_password_opens_the_dashboard(demo, login):
    assert b"My support requests" in login(AMY).data


def test_wrong_password_and_unknown_email_get_the_same_message(demo, login):
    assert b"Wrong email or password" in login(AMY, WRONG).data
    assert b"Wrong email or password" in login("nobody@example.com", WRONG).data


def test_account_locks_after_5_wrong_passwords(app, demo, login):
    for _ in range(5):
        login(AMY, WRONG)
    # the right password fails while the account is locked
    assert b"My support requests" not in login(AMY).data
    with app.app_context():
        assert User.query.filter_by(email=AMY).first().locked_until is not None


def test_lock_ends_after_15_minutes(app, demo, login):
    with app.app_context():
        amy = User.query.filter_by(email=AMY).first()
        amy.locked_until = now() - timedelta(minutes=1)
        db.session.commit()
    assert b"My support requests" in login(AMY).data


def test_too_many_login_tries_are_blocked(client):
    codes = [client.post("/login", data={"email": "x@example.com", "password": "y"}).status_code
             for _ in range(11)]
    assert codes[9] == 200
    assert codes[10] == 429


def test_form_without_csrf_token_is_refused(app, client, demo):
    app.config["WTF_CSRF_ENABLED"] = True
    response = client.post("/login", data={"email": AMY, "password": "DemoPass-2026!"})
    assert response.status_code == 400


def test_logout_only_works_with_post(client, demo, login):
    login(AMY)
    assert client.get("/logout").status_code == 405
    assert b"You have logged out" in client.post("/logout", follow_redirects=True).data


def test_session_cookie_is_protected(client, demo):
    response = client.post("/login", data={"email": AMY, "password": "DemoPass-2026!"})
    cookie = response.headers["Set-Cookie"]
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie


def test_session_ends_after_30_minutes(app):
    assert app.config["PERMANENT_SESSION_LIFETIME"] == timedelta(minutes=30)


def test_security_headers_are_set(client):
    response = client.get("/")
    assert response.headers["Content-Security-Policy"] == "default-src 'self'; img-src 'self' data:"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_private_pages_are_not_cached(client, demo, login):
    login(AMY)
    assert client.get("/student/").headers["Cache-Control"] == "no-store"


def test_logged_out_user_is_sent_to_login(client):
    response = client.get("/student/")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_student_cannot_open_staff_or_admin_pages(client, demo, login):
    login(AMY)
    assert client.get("/staff/").status_code == 403
    assert client.get("/admin/").status_code == 403


def test_staff_cannot_open_admin_pages(client, demo, login):
    login(SAM)
    assert client.get("/admin/").status_code == 403


def test_each_role_lands_on_its_own_dashboard(client, demo, login):
    assert b"Cases assigned to you" in login(SAM).data
    client.post("/logout")
    assert b"User and case tools" in login(ADMIN).data


def test_deactivated_user_is_logged_out(app, client, demo, login):
    login(AMY)
    with app.app_context():
        amy = User.query.filter_by(email=AMY).first()
        amy.is_active = False
        db.session.commit()
    assert client.get("/student/").status_code == 302


def test_error_pages_are_friendly(client):
    response = client.get("/no-such-page")
    assert response.status_code == 404
    assert b"find that page" in response.data


def test_logins_and_logouts_are_audited(app, client, demo, login):
    login(AMY, WRONG)
    login(AMY)
    client.post("/logout")
    with app.app_context():
        actions = [entry.action for entry in AuditLog.query.order_by(AuditLog.id)]
    assert actions == ["login failed", "login", "logout"]
