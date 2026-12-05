from flask_wtf import FlaskForm
from wtforms import BooleanField, EmailField, PasswordField, SelectField, TextAreaField
from wtforms.validators import DataRequired, Email, Length

from app.models import CATEGORIES, PRIORITIES, STATUSES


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
