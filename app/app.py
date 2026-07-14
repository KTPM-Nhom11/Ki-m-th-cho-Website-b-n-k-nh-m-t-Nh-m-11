"""Application Factory cho hệ thống Eyewear Shop.

File này chịu trách nhiệm khởi tạo và cấu hình đối tượng Flask,
đăng ký các extension và các package con (controllers, models, services).
Không chứa route cụ thể và không chứa business logic.
"""

import os

import pyodbc
from sqlalchemy import event

from flask import Flask

from app.config import get_config
from app.extensions import db, login_manager, session_manager, migrate, mail


def create_app(config_name=None):
    """Tạo và cấu hình một instance của ứng dụng Flask.

    Args:
        config_name: Tên môi trường cấu hình ('development', 'production',
            'testing'). Nếu không truyền, sẽ lấy từ biến môi trường FLASK_ENV.

    Returns:
        Đối tượng Flask đã được cấu hình đầy đủ.
    """

    app = Flask(
        __name__,
        static_folder='static',
        template_folder='templates',
    )

    config_class = get_config(config_name)
    app.config.from_object(config_class)

    _ensure_required_directories(app)
    _register_extensions(app)
    _register_blueprints(app)
    _register_login_manager(app)

    return app


def _ensure_required_directories(app):
    """Đảm bảo các thư mục cần thiết (upload, session) tồn tại trước khi chạy."""

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    if app.config.get('SESSION_TYPE') == 'filesystem':
        os.makedirs(app.config['SESSION_FILE_DIR'], exist_ok=True)


def _register_extensions(app):
    """Gắn các extension đã khởi tạo trong extensions.py vào ứng dụng."""

    db.init_app(app)
    migrate.init_app(app, db)
    session_manager.init_app(app)
    mail.init_app(app)
    login_manager.init_app(app)

    _configure_pyodbc_unicode_encoding()


def _configure_pyodbc_unicode_encoding():
    """Cấu hình encoding cho kết nối pyodbc tới SQL Server.

    Chỉ ép encoding UTF-8 cho SQL_CHAR (cột VARCHAR thường) và chiều
    ghi dữ liệu (setencoding). KHÔNG ép SQL_WCHAR/SQL_WMETADATA, vì dữ
    liệu NVARCHAR luôn được ODBC Driver truyền dưới dạng UTF-16LE —
    ép decode bằng UTF-8 sẽ làm vỡ toàn bộ dữ liệu Unicode.
    """

    import pyodbc
    from sqlalchemy import event
    from sqlalchemy.engine import Engine

    @event.listens_for(Engine, 'connect')
    def set_pyodbc_unicode_encoding(dbapi_connection, connection_record):
        if not isinstance(dbapi_connection, pyodbc.Connection):
            return

        dbapi_connection.setdecoding(pyodbc.SQL_CHAR, encoding='utf-8')
        dbapi_connection.setdecoding(pyodbc.SQL_WCHAR, encoding='utf-16le')
        dbapi_connection.setdecoding(pyodbc.SQL_WMETADATA, encoding='utf-16le')


def _register_blueprints(app):
    """Đăng ký toàn bộ Blueprint từ tầng controllers vào ứng dụng.

    Import all_blueprints được đặt bên trong hàm (không import ở đầu
    file) để tránh import vòng lặp: các controller import Service,
    Service import Model, và một số Model cần app context đã sẵn sàng
    trước khi được import an toàn trong một số trường hợp mở rộng sau
    này (VD: Flask-Migrate autogenerate).
    """

    from app.controllers import all_blueprints

    for blueprint in all_blueprints:
        app.register_blueprint(blueprint)


def _register_login_manager(app):
    """Cấu hình Flask-Login: thiết lập user_loader và các thông báo mặc định.

    user_loader là hàm bắt buộc phải khai báo để Flask-Login biết cách
    tải lại đối tượng User từ user_id được lưu trong session ở mỗi
    request. Import Model User được đặt bên trong hàm để tránh import
    vòng lặp giữa app.py và models khi ứng dụng khởi tạo.
    """

    login_manager.login_view = 'auth.login_page'
    login_manager.login_message = 'Vui long dang nhap de tiep tuc.'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        """Tải lại đối tượng User từ id được lưu trong session.

        Args:
            user_id: Id của người dùng dưới dạng chuỗi (do
                User.get_id() trả về str), cần chuyển về int trước khi
                truy vấn.

        Returns:
            User hoặc None nếu không tìm thấy hoặc user_id không hợp lệ.
        """

        from app.models.user_model import User

        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None