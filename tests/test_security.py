from app.extensions import db
from app.models import Case
from app.security import (check_password, decrypt, encrypt, hash_password,
                          password_is_strong)


def test_hash_is_not_the_password():
    password_hash = hash_password("correct horse battery")
    assert password_hash != "correct horse battery"
    assert password_hash.startswith("$argon2")


def test_check_password_accepts_right_and_rejects_wrong():
    password_hash = hash_password("correct horse battery")
    assert check_password(password_hash, "correct horse battery") is True
    assert check_password(password_hash, "wrong password!!") is False


def test_check_password_handles_a_broken_hash():
    assert check_password("not-a-real-hash", "anything") is False


def test_short_passwords_are_not_strong():
    assert password_is_strong("short") is False
    assert password_is_strong("twelve chars") is True


def test_encrypted_text_is_unreadable_and_decrypts_back(app):
    with app.app_context():
        token = encrypt("I can't pay my rent")
        assert "pay my rent" not in token
        assert decrypt(token) == "I can't pay my rent"


def test_case_description_is_stored_encrypted(app):
    with app.app_context():
        case = Case(student_id=1, category="Financial")
        case.set_description("I can't pay my rent")
        db.session.add(case)
        db.session.commit()

        assert "pay my rent" not in case.description
        assert case.get_description() == "I can't pay my rent"
