from app.models import AuditLog, Case, StaffNote, User
from app.security import check_password

NEW_ADMIN = "Ann Admin\nann.admin@example.com\na-long-admin-password\na-long-admin-password\n"


def test_init_db_runs(app):
    result = app.test_cli_runner().invoke(args=["init-db"])
    assert "Databases created" in result.output


def test_seed_demo_adds_users_and_cases(app):
    app.test_cli_runner().invoke(args=["seed-demo"])
    with app.app_context():
        assert User.query.count() == 5
        assert Case.query.count() == 6
        # every status appears at least once
        statuses = {case.status for case in Case.query.all()}
        assert statuses == {"New", "In Progress", "Awaiting Student", "Closed"}


def test_seed_demo_stores_hashes_and_encrypted_text(app):
    app.test_cli_runner().invoke(args=["seed-demo"])
    with app.app_context():
        amy = User.query.filter_by(email="amy.student@example.com").first()
        assert check_password(amy.password_hash, "DemoPass-2026!")

        case = Case.query.filter_by(category="Financial").first()
        # a phrase with a space is never found in encrypted text by chance
        assert "pay rent" not in case.description
        assert "pay rent" in case.get_description()
        assert "GP letter seen" not in StaffNote.query.first().text


def test_seed_demo_does_not_run_twice(app):
    runner = app.test_cli_runner()
    runner.invoke(args=["seed-demo"])
    result = runner.invoke(args=["seed-demo"])
    assert "already there" in result.output
    with app.app_context():
        assert User.query.count() == 5


def test_seed_demo_refuses_to_run_in_production(app):
    app.config["ALLOW_DEMO_DATA"] = False
    result = app.test_cli_runner().invoke(args=["seed-demo"])
    assert "not allowed in production" in result.output
    with app.app_context():
        assert User.query.count() == 0


def test_create_admin_makes_an_admin_who_can_log_in(app, login):
    result = app.test_cli_runner().invoke(args=["create-admin"], input=NEW_ADMIN)
    assert "can now log in" in result.output
    # the password is never shown on screen
    assert "a-long-admin-password" not in result.output
    with app.app_context():
        ann = User.query.filter_by(email="ann.admin@example.com").first()
        assert ann.role == "admin"
        assert check_password(ann.password_hash, "a-long-admin-password")
        assert AuditLog.query.first().action == "user created"
    page = login("ann.admin@example.com", "a-long-admin-password").data
    assert b"Logged in as Ann Admin (admin)" in page


def test_create_admin_refuses_a_short_password(app):
    result = app.test_cli_runner().invoke(args=["create-admin"],
                                          input="Ann Admin\nann.admin@example.com\nshort\nshort\n")
    assert "at least 12 characters" in result.output
    with app.app_context():
        assert User.query.count() == 0
