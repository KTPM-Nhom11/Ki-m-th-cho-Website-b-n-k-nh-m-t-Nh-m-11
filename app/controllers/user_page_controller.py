"""Controller trả về trang HTML cho hồ sơ cá nhân, địa chỉ, đổi mật khẩu."""

from flask import Blueprint, render_template

user_page_bp = Blueprint('user', __name__, url_prefix='/account')


@user_page_bp.route('/profile', methods=['GET'])
def profile_page():
    """Hiển thị trang hồ sơ cá nhân."""

    return render_template('user/profile.html')


@user_page_bp.route('/addresses', methods=['GET'])
def addresses_page():
    """Hiển thị trang quản lý địa chỉ giao hàng."""

    return render_template('user/addresses.html')


@user_page_bp.route('/change-password', methods=['GET'])
def change_password_page():
    """Hiển thị trang đổi mật khẩu."""

    return render_template('user/change_password.html')