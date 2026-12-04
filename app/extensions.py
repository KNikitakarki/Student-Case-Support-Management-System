from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

# shared by every part of the app
db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
# counts requests per IP address, to slow down password guessing
limiter = Limiter(get_remote_address, storage_uri="memory://")
