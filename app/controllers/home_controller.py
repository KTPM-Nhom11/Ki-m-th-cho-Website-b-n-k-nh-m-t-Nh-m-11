"""Controller trả về trang HTML cho trang chủ.

Khác với các Controller API (trả JSON), Page Controller chỉ render
template và không chứa business logic, không gọi Service trực tiếp —
toàn bộ dữ liệu động được nạp phía client thông qua JavaScript gọi
các API tương ứng.
"""

from flask import Blueprint, render_template

home_bp = Blueprint('home', __name__)


@home_bp.route('/', methods=['GET'])
def index():
    """Hiển thị trang chủ."""

    return render_template('home/index.html')