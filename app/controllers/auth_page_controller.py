"""Controller trả về trang HTML cho đăng nhập, đăng ký, quên mật khẩu."""

from flask import Blueprint, render_template

auth_page_bp = Blueprint('auth', __name__)


@auth_page_bp.route('/login', methods=['GET'])
def login_page():
    """Hiển thị trang đăng nhập."""

    return render_template('auth/login.html')


@auth_page_bp.route('/register', methods=['GET'])
def register_page():
    """Hiển thị trang đăng ký."""

    return render_template('auth/register.html')


@auth_page_bp.route('/forgot-password', methods=['GET'])
def forgot_password_page():
    """Hiển thị trang quên mật khẩu."""

    return render_template('auth/forgot_password.html')