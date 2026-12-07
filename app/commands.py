import click
from flask import current_app

from app.audit import log_action
from app.extensions import db
from app.models import Case, Message, StaffNote, User
from app.security import MIN_PASSWORD_LENGTH, hash_password, password_is_strong

# for local demos only, written in the README (seed-demo won't run in production)
DEMO_PASSWORD = "DemoPass-2026!"  # nosec B105


def register_commands(app):
    """Add the flask init-db, create-admin and seed-demo commands."""

    @app.cli.command("init-db")
    def init_db():
        """Create the database tables."""
        db.create_all()
        click.echo("Databases created.")

    @app.cli.command("create-admin")
    @click.option("--name", prompt="Full name")
    @click.option("--email", prompt="Email")
    # the password is typed twice and never shown on screen
    @click.password_option(prompt=f"Password (at least {MIN_PASSWORD_LENGTH} characters)")
    def create_admin(name, email, password):
        """Create an admin account, for example the first admin on a live system."""
        email = email.strip().lower()
        if not password_is_strong(password):
            click.echo(f"The password must be at least {MIN_PASSWORD_LENGTH} characters.")
            return
        if User.query.filter_by(email=email).first():
            click.echo("Someone already has this email.")
            return
        user = User(full_name=name.strip(), email=email, role="admin",
                    password_hash=hash_password(password))
        db.session.add(user)
        db.session.commit()
        log_action("user created",
                   details=f"{user.full_name} (user {user.id}) as admin, from the command line")
        click.echo(f"{user.full_name} can now log in as an admin.")

    @app.cli.command("seed-demo")
    def seed_demo():
        """Add demo users and cases. All of it is invented."""
        # the demo password is public, so these accounts must never reach a live system
        if not current_app.config["ALLOW_DEMO_DATA"]:
            click.echo("Demo data is not allowed in production.")
            return
        if User.query.first():
            click.echo("Demo data is already there.")
            return

        users = {
            "admin": add_user("Alex Admin", "admin@example.com", "admin"),
            "sam": add_user("Sam Wellbeing", "sam.staff@example.com", "staff"),
            "priya": add_user("Priya Finance", "priya.staff@example.com", "staff"),
            "amy": add_user("Amy Student", "amy.student@example.com", "student",
                            "S1000001", "BSc Computer Science"),
            "ben": add_user("Ben Student", "ben.student@example.com", "student",
                            "S1000002", "MSc Data Science"),
        }
        db.session.commit()

        add_case(users["amy"], "Wellbeing", "New",
                 "I have been very stressed about my exams and I can't sleep.")
        add_case(users["amy"], "Other", "New",
                 "Who can I talk to about changing my course?")
        add_case(users["amy"], "Financial", "In Progress",
                 "My student loan payment is late and I can't pay rent this month.",
                 staff=users["priya"], priority="Urgent")
        dyslexia = add_case(users["ben"], "Disability", "Awaiting Student",
                            "I need extra time in exams because of my dyslexia. What do I need to send?",
                            staff=users["sam"])
        add_message(dyslexia, users["sam"], "Could you send a copy of your diagnosis letter?")
        illness = add_case(users["ben"], "Academic", "In Progress",
                           "I missed two weeks of lectures because I was ill. Can I get an extension?",
                           staff=users["sam"])
        add_note(illness, users["sam"], "GP letter seen. Illness confirmed.")
        mould = add_case(users["ben"], "Accommodation", "Closed",
                         "There is mould in my room in halls and it is making me ill.",
                         staff=users["priya"])
        add_note(mould, users["priya"], "Halls team moved Ben to a new room.")
        db.session.commit()

        click.echo(f"Demo data added. Every demo password is: {DEMO_PASSWORD}")


def add_user(name, email, role, student_number=None, course=None):
    # one demo account; every demo account gets the same demo password
    user = User(full_name=name, email=email, role=role, student_number=student_number,
                course=course, password_hash=hash_password(DEMO_PASSWORD))
    db.session.add(user)
    return user


def add_case(student, category, status, text, staff=None, priority="Normal"):
    # one demo request, with its text encrypted
    case = Case(student_id=student.id, category=category, status=status, priority=priority,
                assigned_staff_id=staff.id if staff else None)
    case.set_description(text)
    db.session.add(case)
    return case


def add_message(case, author, text):
    # one demo message on a case, encrypted
    message = Message(author_id=author.id)
    message.set_text(text)
    case.messages.append(message)


def add_note(case, author, text):
    # one demo staff note on a case, encrypted
    note = StaffNote(author_id=author.id)
    note.set_text(text)
    case.staff_notes.append(note)
