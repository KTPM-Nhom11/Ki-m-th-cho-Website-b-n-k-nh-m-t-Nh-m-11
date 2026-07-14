"""Cấu hình ứng dụng Flask cho hệ thống Eyewear Shop.

Lưu ý vị trí file: config.py đặt tại app/config.py (không phải thư mục
gốc dự án), nên BASE_DIR trỏ vào app/. Cần tính riêng PROJECT_ROOT
(thư mục cha của app/) để tìm đúng file .env nằm ở gốc dự án.
"""

import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, os.pardir))

load_dotenv(os.path.join(PROJECT_ROOT, '.env'))


class Config:
    """Lớp cấu hình cơ sở, chứa các thiết lập dùng chung cho mọi môi trường."""

    SECRET_KEY = os.environ.get('SECRET_KEY', 'default-secret-key-change-me')

    DB_DRIVER = os.environ.get('DB_DRIVER', 'ODBC Driver 17 for SQL Server')
    DB_SERVER = os.environ.get('DB_SERVER', 'localhost')
    DB_PORT = os.environ.get('DB_PORT', '1433')
    DB_NAME = os.environ.get('DB_NAME', 'eyewear_shop')
    DB_USERNAME = os.environ.get('DB_USERNAME', 'sa')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', '')

    SQLALCHEMY_DATABASE_URI = (
        f'mssql+pyodbc://{DB_USERNAME}:{DB_PASSWORD}@{DB_SERVER}:{DB_PORT}/'
        f'{DB_NAME}?driver={DB_DRIVER.replace(" ", "+")}'
        f'&TrustServerCertificate=yes'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False

    SESSION_TYPE = os.environ.get('SESSION_TYPE', 'filesystem')
    SESSION_PERMANENT = os.environ.get('SESSION_PERMANENT', 'False') == 'True'
    SESSION_USE_SIGNER = os.environ.get('SESSION_USE_SIGNER', 'True') == 'True'
    SESSION_FILE_DIR = os.path.join(PROJECT_ROOT, 'flask_session')

    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'True') == 'True'
    MAIL_USE_SSL = os.environ.get('MAIL_USE_SSL', 'False') == 'True'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER')

    # BASE_DIR đã là app/, nên KHÔNG nối thêm 'app' vào đường dẫn nữa
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads', 'products')
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 5242880))
    ALLOWED_IMAGE_EXTENSIONS = set(
        os.environ.get('ALLOWED_IMAGE_EXTENSIONS', 'png,jpg,jpeg,webp').split(',')
    )


class DevelopmentConfig(Config):
    """Cấu hình dành cho môi trường phát triển."""

    DEBUG = True
    SQLALCHEMY_ECHO = True


class ProductionConfig(Config):
    """Cấu hình dành cho môi trường triển khai thực tế."""

    DEBUG = False
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True


class TestingConfig(Config):
    """Cấu hình dành cho môi trường kiểm thử."""

    TESTING = True
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig,
}


def get_config(config_name=None):
    """Trả về lớp cấu hình tương ứng với tên môi trường được truyền vào."""

    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'default')
    return config_by_name.get(config_name, DevelopmentConfig)