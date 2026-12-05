from flask_wtf import FlaskForm
from wtforms import BooleanField, EmailField, PasswordField, SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, Optional

from app.models import CATEGORIES, PRIORITIES, ROLES, STATUSES
from app.security import MIN_PASSWORD_LENGTH


class LoginForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField("Password", validators=[DataRequired(), Length(max=200)])


class CaseForm(FlaskForm):
    # only the fixed categories are accepted
    category = SelectField("What do you need help with?", choices=CATEGORIES, validators=[DataRequired()])
    description = TextAreaField("Tell us what is happening",
                                validators=[DataRequired(), Length(min=20, max=5000)])
    urgent = BooleanField("This is urgent")


class MessageForm(FlaskForm):
    text = TextAreaField("Your message", validators=[DataRequired(), Length(max=2000)])


class StatusForm(FlaskForm):
    # only the fixed values are accepted
    status = SelectField("Status", choices=STATUSES)
    priority = SelectField("Priority", choices=PRIORITIES)


class NoteForm(FlaskForm):
    note = TextAreaField("New staff note", validators=[DataRequired(), Length(max=2000)])


class UserForm(FlaskForm):
    full_name = StringField("Full name", validators=[DataRequired(), Length(max=100)])
    email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    # only the three fixed roles can be chosen
    role = SelectField("Role", choices=ROLES)
    student_number = StringField("Student number (students only)", validators=[Optional(), Length(max=20)])
    course = StringField("Course (students only)", validators=[Optional(), Length(max=100)])
    password = PasswordField(f"First password (at least {MIN_PASSWORD_LENGTH} characters)",
                             validators=[DataRequired(), Length(min=MIN_PASSWORD_LENGTH, max=200)])


class RoleForm(FlaskForm):
    role = SelectField("Role", choices=ROLES)


class AssignForm(FlaskForm):
    # the page fills in the list of active staff from the database
    staff_id = SelectField("Assign to", coerce=int)
