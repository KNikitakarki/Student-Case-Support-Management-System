import click

from app.extensions import db
from app.models import Case, Message, StaffNote, User
from app.security import hash_password

# for local demos only, written in the README
DEMO_PASSWORD = "DemoPass-2026!"


def register_commands(app):
    """Add the flask init-db and flask seed-demo commands."""

    @app.cli.command("init-db")
    def init_db():
        """Create the database tables."""
        db.create_all()
        click.echo("Databases created.")

    @app.cli.command("seed-demo")
    def seed_demo():
        """Add demo users and cases. All of it is invented."""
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
    user = User(full_name=name, email=email, role=role, student_number=student_number,
                course=course, password_hash=hash_password(DEMO_PASSWORD))
    db.session.add(user)
    return user


def add_case(student, category, status, text, staff=None, priority="Normal"):
    case = Case(student_id=student.id, category=category, status=status, priority=priority,
                assigned_staff_id=staff.id if staff else None)
    case.set_description(text)
    db.session.add(case)
    return case


def add_message(case, author, text):
    message = Message(author_id=author.id)
    message.set_text(text)
    case.messages.append(message)


def add_note(case, author, text):
    note = StaffNote(author_id=author.id)
    note.set_text(text)
    case.staff_notes.append(note)
