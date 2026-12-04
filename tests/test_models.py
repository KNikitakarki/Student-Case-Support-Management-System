from app.extensions import db
from app.models import Case, Message, User


def make_user(email="amy@example.com", role="student"):
    user = User(full_name="Amy Student", email=email, role=role, password_hash="x")
    db.session.add(user)
    db.session.commit()
    return user


def test_user_is_saved_in_users_database(app):
    with app.app_context():
        make_user()
        assert User.query.count() == 1
        assert User.__bind_key__ == "users"


def test_new_case_starts_as_new_and_normal(app):
    with app.app_context():
        user = make_user()
        case = Case(student_id=user.id, category="Wellbeing", description="text")
        db.session.add(case)
        db.session.commit()
        assert case.status == "New"
        assert case.priority == "Normal"
        assert case.archived is False


def test_deleting_a_case_deletes_its_messages(app):
    with app.app_context():
        user = make_user()
        case = Case(student_id=user.id, category="Other", description="text")
        case.messages.append(Message(author_id=user.id, text="hello"))
        db.session.add(case)
        db.session.commit()

        db.session.delete(case)
        db.session.commit()
        assert Message.query.count() == 0
