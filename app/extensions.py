from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

# shared by every part of the app
db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
