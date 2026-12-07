from datetime import datetime, timezone

from flask_login import UserMixin

from app.extensions import db
from app.security import decrypt, encrypt

ROLES = ["student", "staff", "admin"]
CATEGORIES = ["Academic", "Financial", "Wellbeing", "Disability", "Accommodation", "Other"]
STATUSES = ["New", "In Progress", "Awaiting Student", "Closed"]
PRIORITIES = ["Normal", "Urgent"]


def now():
    # current time in UTC
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    """A student, staff member or admin. Kept in users.db."""
    __bind_key__ = "users"
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    student_number = db.Column(db.String(20), unique=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    course = db.Column(db.String(100))
    role = db.Column(db.String(10), nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    failed_logins = db.Column(db.Integer, default=0, nullable=False)
    locked_until = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=now, nullable=False)


class Case(db.Model):
    """A support request. Kept in cases.db."""
    __tablename__ = "cases"

    id = db.Column(db.Integer, primary_key=True)
    # user ids live in users.db, so these links are checked in the code
    student_id = db.Column(db.Integer, nullable=False, index=True)
    assigned_staff_id = db.Column(db.Integer, index=True)
    category = db.Column(db.String(20), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="New", nullable=False)
    priority = db.Column(db.String(10), default="Normal", nullable=False)
    archived = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=now, nullable=False)
    updated_at = db.Column(db.DateTime, default=now, onupdate=now, nullable=False)

    messages = db.relationship("Message", backref="case", cascade="all, delete-orphan",
                               order_by="Message.created_at")
    staff_notes = db.relationship("StaffNote", backref="case", cascade="all, delete-orphan",
                                  order_by="StaffNote.created_at")

    def set_description(self, text):
        # the description is kept encrypted in the database
        self.description = encrypt(text)

    def get_description(self):
        # decrypt the description to show it on a page
        return decrypt(self.description)


class Message(db.Model):
    """A message on a case. Seen by the student and the assigned staff."""
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    case_id = db.Column(db.Integer, db.ForeignKey("cases.id"), nullable=False)
    author_id = db.Column(db.Integer, nullable=False)
    text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=now, nullable=False)

    def set_text(self, text):
        # messages are kept encrypted in the database
        self.text = encrypt(text)

    def get_text(self):
        # decrypt the message to show it on a page
        return decrypt(self.text)


class StaffNote(db.Model):
    """A private staff note. Never shown to students."""
    __tablename__ = "staff_notes"

    id = db.Column(db.Integer, primary_key=True)
    case_id = db.Column(db.Integer, db.ForeignKey("cases.id"), nullable=False)
    author_id = db.Column(db.Integer, nullable=False)
    text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=now, nullable=False)

    def set_text(self, text):
        # staff notes are kept encrypted in the database
        self.text = encrypt(text)

    def get_text(self):
        # decrypt the note to show it on a page
        return decrypt(self.text)


class AuditLog(db.Model):
    """One recorded action. There is no page to edit or delete these."""
    __tablename__ = "audit_log"

    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=now, nullable=False)
    user_id = db.Column(db.Integer)
    action = db.Column(db.String(50), nullable=False)
    # no link to cases, so the entry stays even if the case is deleted
    case_id = db.Column(db.Integer)
    details = db.Column(db.String(200))
