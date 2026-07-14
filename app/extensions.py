"""Khởi tạo tập trung các extension của Flask, tránh import vòng lặp."""


from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_session import Session
from flask_migrate import Migrate
from flask_mail import Mail

# SQLAlchemy
db = SQLAlchemy()

# Flask-Login
login_manager = LoginManager()
login_manager.login_view = "auth.login"      # Route đăng nhập
login_manager.login_message = "Vui lòng đăng nhập để tiếp tục."
login_manager.login_message_category = "warning"

# Flask-Session
session_manager = Session()

# Flask-Migrate
migrate = Migrate()

# Flask-Mail
mail = Mail()