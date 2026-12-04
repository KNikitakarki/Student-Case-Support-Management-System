from app.models import Case, StaffNote, User
from app.security import check_password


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
