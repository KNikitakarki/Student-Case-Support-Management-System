from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.fernet import Fernet
from flask import current_app

MIN_PASSWORD_LENGTH = 12

password_hasher = PasswordHasher()


def hash_password(password):
    # store only this hash, never the password itself
    return password_hasher.hash(password)


def check_password(password_hash, password):
    """Return True if the password matches the stored hash."""
    try:
        return password_hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def password_is_strong(password):
    # long passwords are harder to guess than short complex ones
    return len(password) >= MIN_PASSWORD_LENGTH


def encrypt(text):
    """Encrypt text before it is saved in the database."""
    fernet = Fernet(current_app.config["FERNET_KEY"])
    return fernet.encrypt(text.encode()).decode()


def decrypt(token):
    """Turn encrypted text from the database back into normal text."""
    fernet = Fernet(current_app.config["FERNET_KEY"])
    return fernet.decrypt(token.encode()).decode()
